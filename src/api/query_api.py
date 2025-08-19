"""
Query API Service - Port 5001
Handles user queries using RAG with Neo4j Knowledge Graph and OpenAI
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

import openai
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationalRetrievalChain
from langchain_neo4j import Neo4jGraph, Neo4jVector
from langchain.prompts import PromptTemplate
from langchain.schema import Document

import redis
from neo4j import GraphDatabase
import hashlib
import asyncio

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.getenv("LOG_FILE", "query_api.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize OpenAI
openai.api_key = os.getenv("OPENAI_API_KEY")

# Global variables for connections
redis_client = None
neo4j_driver = None
neo4j_graph = None
vector_store = None
llm = None
embeddings = None
session_memories = {}

class QueryRequest(BaseModel):
    query: str = Field(..., description="User query")
    session_id: Optional[str] = Field(None, description="Session ID for memory")
    use_knowledge_base: bool = Field(True, description="Whether to use knowledge base")
    use_graph: bool = Field(True, description="Whether to use graph database")

class QueryResponse(BaseModel):
    success: bool
    response: str
    memories_used: int = 0
    knowledge_used: int = 0
    graph_context: Optional[Dict] = None
    error: Optional[str] = None
    timestamp: str

class CacheResponse(BaseModel):
    success: bool
    cache: List[Dict]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources"""
    global redis_client, neo4j_driver, neo4j_graph, vector_store, llm, embeddings
    
    try:
        # Initialize Redis
        redis_client = redis.Redis(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", 6379)),
            db=int(os.getenv("REDIS_DB", 0)),
            password=os.getenv("REDIS_PASSWORD", None),
            decode_responses=True
        )
        logger.info("Redis connected successfully")
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}. Using in-memory cache.")
        redis_client = None
    
    try:
        # Initialize Neo4j
        neo4j_driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            auth=(os.getenv("NEO4J_USERNAME", "neo4j"), os.getenv("NEO4J_PASSWORD"))
        )
        neo4j_graph = Neo4jGraph(
            url=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            username=os.getenv("NEO4J_USERNAME", "neo4j"),
            password=os.getenv("NEO4J_PASSWORD"),
            database=os.getenv("NEO4J_DATABASE", "neo4j")
        )
        logger.info("Neo4j connected successfully")
    except Exception as e:
        logger.error(f"Neo4j connection failed: {e}")
        neo4j_driver = None
        neo4j_graph = None
    
    # Initialize LLM and embeddings
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview"),
        temperature=float(os.getenv("TEMPERATURE", 0.7)),
        max_tokens=int(os.getenv("MAX_TOKENS", 2000))
    )
    
    embeddings = OpenAIEmbeddings(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )
    
    # Initialize vector store
    try:
        vector_store = Chroma(
            persist_directory=os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db"),
            embedding_function=embeddings,
            collection_name=os.getenv("CHROMA_COLLECTION_NAME", "knowledge_base")
        )
        logger.info("Vector store initialized successfully")
    except Exception as e:
        logger.warning(f"Vector store initialization failed: {e}")
        vector_store = None
    
    yield
    
    # Cleanup
    if neo4j_driver:
        neo4j_driver.close()
    if redis_client:
        redis_client.close()

app = FastAPI(
    title="RAG Query API",
    description="Query processing API with Neo4j Knowledge Graph and OpenAI",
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

def get_or_create_session(session_id: Optional[str] = None) -> str:
    """Get existing or create new session"""
    if not session_id:
        session_id = hashlib.md5(str(datetime.now()).encode()).hexdigest()
    
    if session_id not in session_memories:
        session_memories[session_id] = []  # Use list for cache entries
    
    return session_id

def query_neo4j_graph(query: str) -> Dict:
    """Query Neo4j graph for relevant context"""
    if not neo4j_graph:
        return {}
    
    try:
        # Generate Cypher query for the user question
        cypher_template = """
        MATCH (n)
        WHERE toLower(n.name) CONTAINS toLower($query) 
           OR toLower(n.content) CONTAINS toLower($query)
           OR any(prop in keys(n) WHERE toLower(toString(n[prop])) CONTAINS toLower($query))
        WITH n LIMIT 5
        OPTIONAL MATCH (n)-[r]-(connected)
        RETURN n, collect(DISTINCT {
            relationship: type(r),
            node: connected
        }) as connections
        LIMIT 10
        """
        
        with neo4j_driver.session() as session:
            result = session.run(cypher_template, query=query)
            graph_context = []
            
            for record in result:
                node = dict(record["n"])
                connections = record["connections"]
                
                context_item = {
                    "node": node,
                    "connections": []
                }
                
                for conn in connections:
                    if conn["node"]:
                        context_item["connections"].append({
                            "relationship": conn["relationship"],
                            "connected_node": dict(conn["node"])
                        })
                
                graph_context.append(context_item)
            
            return {"graph_context": graph_context}
    
    except Exception as e:
        logger.error(f"Error querying Neo4j: {e}")
        return {}

def get_vector_context(query: str, top_k: int = 5) -> List[str]:
    """Get relevant context from vector store"""
    if not vector_store:
        return []
    
    try:
        docs = vector_store.similarity_search(query, k=top_k)
        return [doc.page_content for doc in docs]
    except Exception as e:
        logger.error(f"Error querying vector store: {e}")
        return []

def save_to_cache(session_id: str, query: str, response: str, memories_used: int, knowledge_used: int):
    """Save query and response to cache"""
    cache_entry = {
        "query": query,
        "response": response,
        "memories_used": memories_used,
        "knowledge_used": knowledge_used,
        "timestamp": datetime.now().isoformat()
    }
    
    if redis_client:
        try:
            key = f"session:{session_id}"
            redis_client.rpush(key, json.dumps(cache_entry))
            redis_client.expire(key, 86400)  # Expire after 24 hours
        except Exception as e:
            logger.error(f"Error saving to Redis: {e}")
    
    # Also save in memory
    if session_id not in session_memories:
        session_memories[session_id] = []
    if isinstance(session_memories[session_id], list):
        session_memories[session_id].append(cache_entry)

@app.post("/api/query", response_model=QueryResponse)
async def process_query(request: QueryRequest, req: Request):
    """Process user query using RAG"""
    try:
        # Get session
        session_id = get_or_create_session(request.session_id)
        
        # Get graph context
        graph_context = {}
        if request.use_graph:
            graph_context = query_neo4j_graph(request.query)
        
        # Get vector context
        vector_context = []
        if request.use_knowledge_base:
            vector_context = get_vector_context(request.query)
        
        # Prepare context for LLM
        context_parts = []
        
        if graph_context.get("graph_context"):
            context_parts.append("Graph Knowledge:")
            for item in graph_context["graph_context"]:
                node_info = f"- {item['node'].get('name', 'Unknown')}: {item['node'].get('content', '')[:200]}"
                context_parts.append(node_info)
                if item["connections"]:
                    for conn in item["connections"][:3]:
                        rel_info = f"  → {conn['relationship']}: {conn['connected_node'].get('name', 'Unknown')}"
                        context_parts.append(rel_info)
        
        if vector_context:
            context_parts.append("\nRelevant Knowledge:")
            for idx, ctx in enumerate(vector_context, 1):
                context_parts.append(f"{idx}. {ctx[:300]}...")
        
        # Create prompt
        context_str = "\n".join(context_parts) if context_parts else "No specific context available."
        
        prompt = f"""
        You are a helpful AI assistant with access to a knowledge graph and vector database.
        
        Context from Knowledge Base:
        {context_str}
        
        User Query: {request.query}
        
        Please provide a comprehensive and helpful response based on the available context and your general knowledge.
        If the context doesn't contain relevant information, provide the best answer you can based on your training.
        """
        
        # Generate response
        response = llm.invoke(prompt)
        response_text = response.content
        
        # Count memories and knowledge used
        memories_used = len(session_memories.get(session_id, [])) if isinstance(session_memories.get(session_id), list) else 0
        knowledge_used = len(vector_context) + len(graph_context.get("graph_context", []))
        
        # Save to cache
        save_to_cache(session_id, request.query, response_text, memories_used, knowledge_used)
        
        return QueryResponse(
            success=True,
            response=response_text,
            memories_used=memories_used,
            knowledge_used=knowledge_used,
            graph_context=graph_context if request.use_graph else None,
            timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        return QueryResponse(
            success=False,
            response="",
            error=str(e),
            timestamp=datetime.now().isoformat()
        )

@app.get("/api/cache", response_model=CacheResponse)
async def get_cache(req: Request):
    """Get session cache"""
    try:
        # Get session ID from headers or cookies
        session_id = req.headers.get("X-Session-ID") or req.cookies.get("session_id")
        
        if not session_id:
            return CacheResponse(success=True, cache=[])
        
        cache = []
        
        # Try Redis first
        if redis_client:
            try:
                key = f"session:{session_id}"
                cached_items = redis_client.lrange(key, 0, -1)
                cache = [json.loads(item) for item in cached_items]
            except Exception as e:
                logger.error(f"Error reading from Redis: {e}")
        
        # Fallback to memory
        if not cache and session_id in session_memories:
            if isinstance(session_memories[session_id], list):
                cache = session_memories[session_id]
        
        return CacheResponse(success=True, cache=cache)
    
    except Exception as e:
        logger.error(f"Error getting cache: {e}")
        return CacheResponse(success=False, cache=[])

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    status = {
        "status": "healthy",
        "redis": redis_client is not None,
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
        port=int(os.getenv("QUERY_API_PORT", 5001))
    )