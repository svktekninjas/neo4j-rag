"""
Knowledge Base API Service - Port 5002
Handles knowledge base ingestion, graph building, and sync operations
"""

import os
import json
import logging
import shutil
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    TextLoader, DirectoryLoader,
    UnstructuredHTMLLoader, JSONLoader
)
from langchain_community.document_loaders import PyPDFLoader as PDFLoader
from langchain.schema import Document

from neo4j import GraphDatabase
import networkx as nx
from bs4 import BeautifulSoup
import requests
import subprocess
import asyncio
from urllib.parse import urlparse
import re
import yaml

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.getenv("LOG_FILE", "kb_api.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global variables
neo4j_driver = None
vector_store = None
embeddings = None
text_splitter = None

class FileIngestRequest(BaseModel):
    file_path: str = Field(..., description="Path to file to ingest")

class FolderIngestRequest(BaseModel):
    folder_path: str = Field(..., description="Path to folder to ingest")
    extensions: Optional[List[str]] = Field([".txt", ".pdf", ".md", ".json"], description="File extensions to process")

class GitIngestRequest(BaseModel):
    repo_url: str = Field(..., description="Git repository URL")
    branch: Optional[str] = Field("main", description="Branch to clone")

class WebsiteIngestRequest(BaseModel):
    url: str = Field(..., description="Website URL to crawl")
    max_depth: int = Field(2, description="Maximum crawl depth")
    max_pages: int = Field(50, description="Maximum pages to crawl")

class SyncCacheRequest(BaseModel):
    cache_entries: List[Dict] = Field(..., description="Cache entries to sync")

class KBStatsResponse(BaseModel):
    total_chunks: int
    kb_chunks: int
    web_memories: int
    unique_sources: int
    source_types: Dict[str, List[str]]
    graph_nodes: int
    graph_relationships: int

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources"""
    global neo4j_driver, vector_store, embeddings, text_splitter
    
    try:
        # Initialize Neo4j
        neo4j_driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            auth=(os.getenv("NEO4J_USERNAME", "neo4j"), os.getenv("NEO4J_PASSWORD"))
        )
        logger.info("Neo4j connected successfully")
        
        # Create constraints and indexes for all entity types
        with neo4j_driver.session() as session:
            # Document constraints
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:Document) REQUIRE n.id IS UNIQUE")
            session.run("CREATE INDEX IF NOT EXISTS FOR (n:Document) ON (n.source)")
            session.run("CREATE INDEX IF NOT EXISTS FOR (n:Document) ON (n.file_type)")
            
            # Legacy Entity constraint (for backward compatibility)
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:Entity) REQUIRE n.name IS UNIQUE")
            session.run("CREATE INDEX IF NOT EXISTS FOR (n:Entity) ON (n.type)")
            
            # Infrastructure entity constraints
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:TerraformResource) REQUIRE n.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:CloudFormationResource) REQUIRE n.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:AWSService) REQUIRE n.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:TerraformVariable) REQUIRE n.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:TerraformModule) REQUIRE n.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:CloudFormationParameter) REQUIRE n.name IS UNIQUE")
    except Exception as e:
        logger.error(f"Neo4j connection failed: {e}")
        neo4j_driver = None
    
    # Initialize embeddings
    embeddings = OpenAIEmbeddings(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )
    
    # Initialize vector store
    persist_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
    os.makedirs(persist_dir, exist_ok=True)
    
    try:
        vector_store = Chroma(
            persist_directory=persist_dir,
            embedding_function=embeddings,
            collection_name=os.getenv("CHROMA_COLLECTION_NAME", "knowledge_base")
        )
        logger.info("Vector store initialized successfully")
    except Exception as e:
        logger.error(f"Vector store initialization failed: {e}")
        vector_store = None
    
    # Initialize text splitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=int(os.getenv("MAX_CHUNK_SIZE", 1000)),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", 200)),
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    yield
    
    # Cleanup
    if neo4j_driver:
        neo4j_driver.close()

app = FastAPI(
    title="Knowledge Base API",
    description="API for managing knowledge base, graph operations, and data ingestion",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://localhost:8001", "http://127.0.0.1:8000", "http://127.0.0.1:8001", "file://"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_entities_and_relations(text: str, metadata: Dict = None) -> Dict:
    """Extract entities and relationships for Infrastructure as Code"""
    entities = []
    relations = []
    
    # Determine file type from metadata
    file_path = metadata.get('source', '') if metadata else ''
    file_ext = Path(file_path).suffix.lower() if file_path else ''
    
    # AWS Services list
    aws_services = {
        'EC2', 'VPC', 'RDS', 'S3', 'IAM', 'Lambda', 'ECS', 'EKS', 
        'DynamoDB', 'CloudFront', 'Route53', 'SNS', 'SQS', 'ECR',
        'ElastiCache', 'Redshift', 'Kinesis', 'CloudWatch', 'KMS'
    }
    
    if file_ext in ['.tf', '.tfvars']:
        # Terraform extraction
        entities, relations = extract_terraform_entities(text, entities, relations)
    elif file_ext in ['.yaml', '.yml']:
        # CloudFormation extraction
        entities, relations = extract_cloudformation_entities(text, entities, relations)
    elif file_ext == '.json':
        # Could be CloudFormation JSON or Terraform state
        if 'AWSTemplateFormatVersion' in text:
            entities, relations = extract_cloudformation_entities(text, entities, relations)
        elif 'terraform_version' in text:
            entities, relations = extract_terraform_state_entities(text, entities, relations)
    else:
        # Generic extraction for other files
        entities, relations = extract_generic_infrastructure_entities(text, entities, relations, aws_services)
    
    return {"entities": entities, "relations": relations}

def extract_terraform_entities(text: str, entities: list, relations: list) -> tuple:
    """Extract Terraform-specific entities"""
    # Extract resources: resource "aws_vpc" "main"
    resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"'
    for match in re.finditer(resource_pattern, text):
        resource_type = match.group(1)
        resource_name = match.group(2)
        
        entities.append({
            "name": f"{resource_type}.{resource_name}",
            "type": "TerraformResource",
            "resource_type": resource_type
        })
        
        # Extract AWS service from resource type
        if resource_type.startswith('aws_'):
            service = extract_aws_service_from_resource(resource_type)
            if service:
                entities.append({"name": service, "type": "AWSService"})
                relations.append({
                    "source": f"{resource_type}.{resource_name}",
                    "target": service,
                    "type": "BELONGS_TO_SERVICE"
                })
    
    # Extract variables: var.vpc_cidr
    variable_pattern = r'var\.([\w_]+)'
    for match in re.finditer(variable_pattern, text):
        var_name = match.group(1)
        entities.append({
            "name": f"var.{var_name}",
            "type": "TerraformVariable"
        })
    
    # Extract modules: module "vpc"
    module_pattern = r'module\s+"([^"]+)"'
    for match in re.finditer(module_pattern, text):
        module_name = match.group(1)
        entities.append({
            "name": f"module.{module_name}",
            "type": "TerraformModule"
        })
    
    # Extract outputs
    output_pattern = r'output\s+"([^"]+)"'
    for match in re.finditer(output_pattern, text):
        output_name = match.group(1)
        entities.append({
            "name": f"output.{output_name}",
            "type": "TerraformOutput"
        })
    
    return entities, relations

def extract_cloudformation_entities(text: str, entities: list, relations: list) -> tuple:
    """Extract CloudFormation-specific entities"""
    # Extract resource types
    type_pattern = r'Type:\s*(AWS::[:\w]+)'
    for match in re.finditer(type_pattern, text):
        resource_type = match.group(1)
        entities.append({
            "name": resource_type,
            "type": "CloudFormationResourceType"
        })
        
        # Extract service
        if '::' in resource_type:
            service = resource_type.split('::')[1]
            entities.append({"name": service, "type": "AWSService"})
    
    # Extract Parameters
    param_pattern = r'Parameters:\s*\n\s+(\w+):'
    for match in re.finditer(param_pattern, text):
        param_name = match.group(1)
        entities.append({
            "name": param_name,
            "type": "CloudFormationParameter"
        })
    
    # Extract !Ref references
    ref_pattern = r'!Ref\s+(\w+)'
    for match in re.finditer(ref_pattern, text):
        ref_name = match.group(1)
        entities.append({
            "name": ref_name,
            "type": "CloudFormationReference"
        })
    
    # Extract DependsOn
    depends_pattern = r'DependsOn:\s+(\w+)'
    for match in re.finditer(depends_pattern, text):
        dependency = match.group(1)
        relations.append({
            "source": "CurrentResource",
            "target": dependency,
            "type": "DEPENDS_ON"
        })
    
    return entities, relations

def extract_terraform_state_entities(text: str, entities: list, relations: list) -> tuple:
    """Extract entities from Terraform state files"""
    try:
        state = json.loads(text)
        if 'resources' in state:
            for resource in state.get('resources', []):
                resource_type = resource.get('type', '')
                resource_name = resource.get('name', '')
                
                entities.append({
                    "name": f"{resource_type}.{resource_name}",
                    "type": "TerraformStateResource"
                })
    except:
        pass
    
    return entities, relations

def extract_generic_infrastructure_entities(text: str, entities: list, relations: list, aws_services: set) -> tuple:
    """Generic extraction for infrastructure concepts"""
    # Look for AWS service mentions
    for service in aws_services:
        if re.search(r'\b' + service + r'\b', text, re.IGNORECASE):
            entities.append({
                "name": service,
                "type": "AWSService"
            })
    
    # Common infrastructure terms
    infra_terms = {
        'subnet': 'NetworkComponent',
        'vpc': 'NetworkComponent',
        'security group': 'SecurityComponent',
        'load balancer': 'NetworkComponent',
        'database': 'DataComponent',
        'instance': 'ComputeComponent',
        'cluster': 'ComputeComponent',
        'bucket': 'StorageComponent'
    }
    
    for term, component_type in infra_terms.items():
        if term in text.lower():
            entities.append({
                "name": term.title().replace(' ', ''),
                "type": component_type
            })
    
    return entities, relations

def extract_aws_service_from_resource(resource_type: str) -> str:
    """Map Terraform resource types to AWS services"""
    service_mapping = {
        'aws_instance': 'EC2',
        'aws_vpc': 'VPC',
        'aws_subnet': 'VPC',
        'aws_security_group': 'EC2',
        'aws_s3_bucket': 'S3',
        'aws_rds_cluster': 'RDS',
        'aws_db_instance': 'RDS',
        'aws_lambda_function': 'Lambda',
        'aws_iam_role': 'IAM',
        'aws_iam_policy': 'IAM',
        'aws_ecs_cluster': 'ECS',
        'aws_eks_cluster': 'EKS',
        'aws_ecr_repository': 'ECR',
        'aws_dynamodb_table': 'DynamoDB'
    }
    return service_mapping.get(resource_type, None)

def add_to_neo4j(documents: List[Document], source: str):
    """Add documents and extracted entities to Neo4j"""
    if not neo4j_driver:
        logger.warning("Neo4j not available, skipping graph operations")
        return
    
    try:
        with neo4j_driver.session() as session:
            for doc in documents:
                # Create document node with file type
                doc_id = hashlib.md5(doc.page_content.encode()).hexdigest()
                file_ext = Path(doc.metadata.get('source', '')).suffix if doc.metadata else ''
                
                session.run("""
                    MERGE (d:Document {id: $id})
                    SET d.content = $content,
                        d.source = $source,
                        d.metadata = $metadata,
                        d.file_type = $file_type,
                        d.created_at = datetime()
                """, id=doc_id, content=doc.page_content[:1000], 
                    source=source, metadata=json.dumps(doc.metadata),
                    file_type=file_ext)
                
                # Extract and create entities with metadata context
                extracted = extract_entities_and_relations(doc.page_content, doc.metadata)
                
                for entity in extracted["entities"]:
                    entity_type = entity.get("type", "Entity")
                    entity_name = entity["name"]
                    
                    # Create node with dynamic label based on entity type
                    # For backward compatibility, also add as Entity
                    if entity_type in ["TerraformResource", "CloudFormationResource", "AWSService",
                                      "TerraformVariable", "TerraformModule", "CloudFormationParameter",
                                      "TerraformOutput", "CloudFormationReference"]:
                        # Create with specific type
                        session.run(f"""
                            MERGE (e:{entity_type} {{name: $name}})
                            WITH e
                            MATCH (d:Document {{id: $doc_id}})
                            MERGE (d)-[:DEFINES]->(e)
                        """, name=entity_name, doc_id=doc_id)
                    else:
                        # Fallback to Entity for other types
                        session.run("""
                            MERGE (e:Entity {name: $name})
                            SET e.type = $type
                            WITH e
                            MATCH (d:Document {id: $doc_id})
                            MERGE (d)-[:MENTIONS]->(e)
                        """, name=entity_name, type=entity_type, doc_id=doc_id)
                
                # Create relationships between entities
                for relation in extracted["relations"]:
                    rel_type = relation.get("type", "RELATED")
                    # Use MERGE for relationships with specific types
                    session.run(f"""
                        MATCH (source {{name: $source}})
                        MATCH (target {{name: $target}})
                        MERGE (source)-[r:{rel_type}]->(target)
                        SET r.created_at = datetime()
                    """, source=relation["source"], target=relation["target"])
        
        logger.info(f"Added {len(documents)} documents to Neo4j")
    except Exception as e:
        logger.error(f"Error adding to Neo4j: {e}")

def load_file(file_path: str) -> List[Document]:
    """Load a single file"""
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    try:
        if path.suffix == ".pdf":
            loader = PDFLoader(str(path))
        elif path.suffix == ".json":
            loader = JSONLoader(str(path), jq_schema=".", text_content=False)
        elif path.suffix in [".html", ".htm"]:
            loader = UnstructuredHTMLLoader(str(path))
        else:
            loader = TextLoader(str(path))
        
        documents = loader.load()
        return text_splitter.split_documents(documents)
    except Exception as e:
        logger.error(f"Error loading file {file_path}: {e}")
        raise

@app.post("/api/kb/ingest/file")
async def ingest_file(request: FileIngestRequest):
    """Ingest a single file into the knowledge base"""
    global vector_store
    try:
        documents = load_file(request.file_path)
        
        # Add to vector store
        if vector_store:
            logger.info(f"Adding {len(documents)} documents to vector store")
            ids = vector_store.add_documents(documents)
            logger.info(f"Documents added to vector store successfully. Added {len(ids)} documents")
        else:
            logger.warning("Vector store is not initialized!")
        
        # Add to Neo4j
        add_to_neo4j(documents, request.file_path)
        
        return {
            "success": True,
            "file": request.file_path,
            "chunks_created": len(documents)
        }
    except Exception as e:
        logger.error(f"Error ingesting file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/kb/ingest/folder")
async def ingest_folder(request: FolderIngestRequest):
    """Ingest all files in a folder"""
    global vector_store
    try:
        folder_path = Path(request.folder_path)
        
        if not folder_path.exists():
            raise FileNotFoundError(f"Folder not found: {request.folder_path}")
        
        all_documents = []
        files_processed = 0
        
        for ext in request.extensions:
            pattern = f"**/*{ext}"
            for file_path in folder_path.glob(pattern):
                try:
                    documents = load_file(str(file_path))
                    all_documents.extend(documents)
                    files_processed += 1
                except Exception as e:
                    logger.warning(f"Skipping file {file_path}: {e}")
        
        # Add to vector store
        if vector_store and all_documents:
            logger.info(f"Adding {len(all_documents)} documents to vector store")
            ids = vector_store.add_documents(all_documents)
            logger.info(f"Documents added to vector store successfully. Added {len(ids)} documents")
        
        # Add to Neo4j
        if all_documents:
            add_to_neo4j(all_documents, request.folder_path)
        
        return {
            "success": True,
            "folder": request.folder_path,
            "files_processed": files_processed,
            "total_chunks": len(all_documents)
        }
    except Exception as e:
        logger.error(f"Error ingesting folder: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/kb/ingest/git")
async def ingest_git_repo(request: GitIngestRequest):
    """Clone and ingest a git repository"""
    try:
        # Create temp directory for cloning
        repo_name = urlparse(request.repo_url).path.split("/")[-1].replace(".git", "")
        temp_dir = Path(f"./temp_repos/{repo_name}")
        
        # Remove if exists
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        
        # Clone repository
        subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", request.branch, request.repo_url, str(temp_dir)],
            check=True,
            capture_output=True
        )
        
        # Ingest as folder
        folder_request = FolderIngestRequest(
            folder_path=str(temp_dir),
            extensions=[".md", ".txt", ".py", ".js", ".json", ".yaml", ".yml"]
        )
        
        result = await ingest_folder(folder_request)
        
        # Cleanup
        shutil.rmtree(temp_dir)
        
        return {
            "success": True,
            "repository": request.repo_url,
            "files_processed": result["files_processed"],
            "total_chunks": result["total_chunks"]
        }
    except Exception as e:
        logger.error(f"Error ingesting git repo: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/kb/ingest/website")
async def ingest_website(request: WebsiteIngestRequest):
    """Crawl and ingest a website"""
    try:
        visited = set()
        documents = []
        
        def crawl_page(url: str, depth: int = 0):
            if depth > request.max_depth or len(visited) >= request.max_pages:
                return
            
            if url in visited:
                return
            
            visited.add(url)
            
            try:
                response = requests.get(url, timeout=10)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract text
                text = soup.get_text(separator=' ', strip=True)
                
                # Create document
                doc = Document(
                    page_content=text,
                    metadata={"source": url, "title": soup.title.string if soup.title else ""}
                )
                documents.append(doc)
                
                # Find links
                if depth < request.max_depth:
                    base_domain = urlparse(url).netloc
                    for link in soup.find_all('a', href=True):
                        next_url = link['href']
                        if not next_url.startswith('http'):
                            next_url = f"{url.rstrip('/')}/{next_url.lstrip('/')}"
                        
                        if urlparse(next_url).netloc == base_domain:
                            crawl_page(next_url, depth + 1)
            
            except Exception as e:
                logger.warning(f"Error crawling {url}: {e}")
        
        # Start crawling
        crawl_page(request.url)
        
        # Split documents
        split_docs = text_splitter.split_documents(documents)
        
        # Add to vector store
        if vector_store and split_docs:
            vector_store.add_documents(split_docs)
        
        # Add to Neo4j
        if split_docs:
            add_to_neo4j(split_docs, request.url)
        
        return {
            "success": True,
            "website": request.url,
            "pages_processed": len(documents),
            "chunks_created": len(split_docs)
        }
    except Exception as e:
        logger.error(f"Error ingesting website: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/kb/sync-cache")
async def sync_cache_to_kb(request: SyncCacheRequest):
    """Sync query cache entries to knowledge base"""
    try:
        documents = []
        
        for entry in request.cache_entries:
            # Create document from cache entry
            doc = Document(
                page_content=f"Query: {entry['query']}\nResponse: {entry['response']}",
                metadata={
                    "source": "query_cache",
                    "timestamp": entry.get("timestamp", ""),
                    "type": "conversation"
                }
            )
            documents.append(doc)
        
        # Split documents
        split_docs = text_splitter.split_documents(documents)
        
        # Add to vector store
        if vector_store and split_docs:
            vector_store.add_documents(split_docs)
        
        # Add to Neo4j
        if split_docs:
            add_to_neo4j(split_docs, "query_cache")
        
        return {
            "success": True,
            "synced_count": len(request.cache_entries),
            "chunks_created": len(split_docs)
        }
    except Exception as e:
        logger.error(f"Error syncing cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/kb/stats", response_model=KBStatsResponse)
async def get_kb_stats():
    """Get knowledge base statistics"""
    try:
        stats = {
            "total_chunks": 0,
            "kb_chunks": 0,
            "web_memories": 0,
            "unique_sources": 0,
            "source_types": {
                "files": [],
                "folders": [],
                "repos": [],
                "websites": []
            },
            "graph_nodes": 0,
            "graph_relationships": 0
        }
        
        # Get vector store stats
        if vector_store:
            try:
                # Get the collection and count documents
                collection = vector_store._collection
                count = collection.count()
                stats["kb_chunks"] = count
            except Exception as e:
                logger.warning(f"Could not get vector store count: {e}")
                # Fallback: count documents in Neo4j
                try:
                    if neo4j_driver:
                        with neo4j_driver.session() as session:
                            result = session.run("MATCH (d:Document) RETURN count(d) as count")
                            stats["kb_chunks"] = result.single()["count"]
                except:
                    pass
        
        # Get Neo4j stats
        if neo4j_driver:
            try:
                with neo4j_driver.session() as session:
                    # Count nodes
                    result = session.run("MATCH (n) RETURN count(n) as count")
                    stats["graph_nodes"] = result.single()["count"]
                    
                    # Count relationships
                    result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                    stats["graph_relationships"] = result.single()["count"]
                    
                    # Get unique sources
                    result = session.run("MATCH (d:Document) RETURN DISTINCT d.source as source")
                    sources = [record["source"] for record in result]
                    stats["unique_sources"] = len(sources)
                    
                    # Categorize sources
                    for source in sources:
                        if source.startswith("http"):
                            stats["source_types"]["websites"].append(source)
                        elif source.endswith(".git"):
                            stats["source_types"]["repos"].append(source)
                        elif "/" in source:
                            if "." in source.split("/")[-1]:
                                stats["source_types"]["files"].append(source)
                            else:
                                stats["source_types"]["folders"].append(source)
            except Exception as e:
                logger.error(f"Error getting Neo4j stats: {e}")
        
        stats["total_chunks"] = stats["kb_chunks"] + stats["web_memories"]
        
        return KBStatsResponse(**stats)
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/kb/graph")
async def get_graph_data(limit: int = 100, node_type: str = None):
    """Get graph data for visualization"""
    if not neo4j_driver:
        raise HTTPException(status_code=503, detail="Neo4j not available")
    
    try:
        with neo4j_driver.session() as session:
            # Build query based on node_type filter
            if node_type:
                # Get specific node type and its relationships
                query = f"""
                    MATCH (n:{node_type})
                    OPTIONAL MATCH (n)-[r]-(m)
                    WITH n, collect({{
                        relationship: type(r),
                        target: m,
                        targetLabels: labels(m)
                    }}) as relationships
                    RETURN n, relationships
                    LIMIT $limit
                """
            else:
                # Get all nodes and relationships
                query = """
                    MATCH (n)
                    WITH n LIMIT $limit
                    OPTIONAL MATCH (n)-[r]-(m)
                    WITH n, collect({
                        relationship: type(r),
                        target: m,
                        targetLabels: labels(m),
                        direction: CASE 
                            WHEN startNode(r) = n THEN 'outgoing'
                            ELSE 'incoming'
                        END
                    }) as relationships
                    RETURN n, relationships
                """
            
            result = session.run(query, limit=limit)
            
            nodes = []
            edges = []
            node_ids = set()
            
            for record in result:
                node = record['n']
                node_id = node.element_id if hasattr(node, 'element_id') else node.id
                
                # Add node if not already added
                if node_id not in node_ids:
                    node_data = {
                        'id': str(node_id),
                        'label': node.get('name', '') or node.get('id', '')[:20] + '...',
                        'type': list(node.labels)[0] if node.labels else 'Unknown',
                        'properties': dict(node)
                    }
                    
                    # Simplify properties for display
                    if 'content' in node_data['properties']:
                        node_data['properties']['content'] = node_data['properties']['content'][:100] + '...'
                    
                    nodes.append(node_data)
                    node_ids.add(node_id)
                
                # Add relationships
                for rel in record['relationships']:
                    if rel['target']:
                        target = rel['target']
                        target_id = target.element_id if hasattr(target, 'element_id') else target.id
                        
                        # Add target node if not already added
                        if target_id not in node_ids:
                            target_data = {
                                'id': str(target_id),
                                'label': target.get('name', '') or target.get('id', '')[:20] + '...',
                                'type': rel['targetLabels'][0] if rel['targetLabels'] else 'Unknown',
                                'properties': dict(target)
                            }
                            
                            if 'content' in target_data['properties']:
                                target_data['properties']['content'] = target_data['properties']['content'][:100] + '...'
                            
                            nodes.append(target_data)
                            node_ids.add(target_id)
                        
                        # Add edge
                        direction = rel.get('direction', 'outgoing')
                        edge = {
                            'id': f"{node_id}-{rel['relationship']}-{target_id}",
                            'source': str(node_id) if direction == 'outgoing' else str(target_id),
                            'target': str(target_id) if direction == 'outgoing' else str(node_id),
                            'label': rel['relationship']
                        }
                        
                        # Avoid duplicate edges
                        if edge not in edges:
                            edges.append(edge)
            
            return {
                'nodes': nodes,
                'edges': edges,
                'nodeCount': len(nodes),
                'edgeCount': len(edges)
            }
            
    except Exception as e:
        logger.error(f"Error getting graph data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/kb/node-types")
async def get_node_types():
    """Get all available node types in the graph"""
    if not neo4j_driver:
        raise HTTPException(status_code=503, detail="Neo4j not available")
    
    try:
        with neo4j_driver.session() as session:
            result = session.run("""
                CALL db.labels() YIELD label
                WITH label
                MATCH (n) WHERE label IN labels(n)
                RETURN label, count(n) as count
                ORDER BY count DESC
            """)
            
            node_types = []
            for record in result:
                node_types.append({
                    'type': record['label'],
                    'count': record['count']
                })
            
            return node_types
            
    except Exception as e:
        logger.error(f"Error getting node types: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    status = {
        "status": "healthy",
        "neo4j": neo4j_driver is not None,
        "vector_store": vector_store is not None,
        "timestamp": datetime.now().isoformat()
    }
    return status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("KB_API_PORT", 5002))
    )