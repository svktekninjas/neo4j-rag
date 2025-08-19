#!/usr/bin/env python3
"""
Initialize Knowledge Base
Sets up the initial knowledge base from the cloned repository and sample data
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import List, Dict
import asyncio
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class KnowledgeBaseInitializer:
    """Initialize the knowledge base with sample data"""
    
    def __init__(self):
        self.kb_api_url = f"http://localhost:{os.getenv('KB_API_PORT', 5002)}"
        self.data_sources = []
        
    def identify_data_sources(self) -> List[Dict]:
        """Identify available data sources"""
        sources = []
        
        # Check cloned repository data
        repo_path = Path("Knowledge-Graph-for-RAG-using-Neo4j")
        if repo_path.exists():
            # Add cleaned text files
            cleaned_path = repo_path / "data" / "cleaned"
            if cleaned_path.exists():
                for file in cleaned_path.glob("*.txt"):
                    sources.append({
                        "type": "file",
                        "path": str(file),
                        "description": f"Cleaned text: {file.stem}"
                    })
            
            # Add JSON files
            json_path = repo_path / "data" / "json"
            if json_path.exists():
                for file in json_path.glob("*.json"):
                    sources.append({
                        "type": "file",
                        "path": str(file),
                        "description": f"JSON data: {file.stem}"
                    })
        
        # Check TF folder for infrastructure docs
        tf_path = Path("/Users/swaroop/TF")
        if tf_path.exists():
            sources.append({
                "type": "folder",
                "path": str(tf_path),
                "description": "Terraform infrastructure code",
                "extensions": [".tf", ".tfvars", ".yaml", ".yml"]
            })
        
        # Add web interface documentation
        web_path = Path("web")
        if web_path.exists():
            sources.append({
                "type": "folder",
                "path": str(web_path),
                "description": "Web interface files",
                "extensions": [".html", ".js", ".css"]
            })
        
        return sources
    
    async def check_service_health(self) -> bool:
        """Check if KB API service is running"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.kb_api_url}/health") as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"KB API is healthy: {data}")
                        return True
        except Exception as e:
            logger.error(f"KB API not accessible: {e}")
            return False
        
        return False
    
    async def ingest_file(self, file_path: str) -> bool:
        """Ingest a single file"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.kb_api_url}/api/kb/ingest/file",
                    json={"file_path": file_path}
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"✓ Ingested {file_path}: {data.get('chunks_created')} chunks")
                        return True
                    else:
                        logger.error(f"Failed to ingest {file_path}: {response.status}")
        except Exception as e:
            logger.error(f"Error ingesting {file_path}: {e}")
        
        return False
    
    async def ingest_folder(self, folder_path: str, extensions: List[str] = None) -> bool:
        """Ingest a folder"""
        try:
            payload = {"folder_path": folder_path}
            if extensions:
                payload["extensions"] = extensions
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.kb_api_url}/api/kb/ingest/folder",
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"✓ Ingested {folder_path}: {data.get('files_processed')} files, {data.get('total_chunks')} chunks")
                        return True
                    else:
                        logger.error(f"Failed to ingest {folder_path}: {response.status}")
        except Exception as e:
            logger.error(f"Error ingesting {folder_path}: {e}")
        
        return False
    
    async def get_stats(self) -> Dict:
        """Get knowledge base statistics"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.kb_api_url}/api/kb/stats") as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
        
        return {}
    
    async def initialize(self):
        """Initialize the knowledge base"""
        logger.info("=" * 60)
        logger.info("KNOWLEDGE BASE INITIALIZATION")
        logger.info("=" * 60)
        
        # Check service health
        logger.info("\n1. Checking KB API service...")
        if not await self.check_service_health():
            logger.error("KB API service is not running. Please start services first:")
            logger.error("  python start_services.py")
            return False
        
        # Get initial stats
        logger.info("\n2. Getting initial statistics...")
        initial_stats = await self.get_stats()
        logger.info(f"Current KB stats: {initial_stats.get('total_chunks', 0)} chunks, {initial_stats.get('unique_sources', 0)} sources")
        
        # Identify data sources
        logger.info("\n3. Identifying data sources...")
        sources = self.identify_data_sources()
        
        if not sources:
            logger.warning("No data sources found")
            return False
        
        logger.info(f"Found {len(sources)} data sources:")
        for source in sources:
            logger.info(f"  - {source['description']}")
        
        # Ask user confirmation
        response = input("\nProceed with ingestion? (y/n): ")
        if response.lower() != 'y':
            logger.info("Ingestion cancelled")
            return False
        
        # Ingest data
        logger.info("\n4. Ingesting data sources...")
        success_count = 0
        
        for source in sources:
            if source["type"] == "file":
                if await self.ingest_file(source["path"]):
                    success_count += 1
            elif source["type"] == "folder":
                if await self.ingest_folder(source["path"], source.get("extensions")):
                    success_count += 1
        
        logger.info(f"\nIngested {success_count}/{len(sources)} sources successfully")
        
        # Get final stats
        logger.info("\n5. Final statistics...")
        final_stats = await self.get_stats()
        logger.info(f"Knowledge base now contains:")
        logger.info(f"  - {final_stats.get('total_chunks', 0)} chunks")
        logger.info(f"  - {final_stats.get('graph_nodes', 0)} graph nodes")
        logger.info(f"  - {final_stats.get('graph_relationships', 0)} relationships")
        logger.info(f"  - {final_stats.get('unique_sources', 0)} unique sources")
        
        # Create sample queries
        logger.info("\n6. Creating sample queries for testing...")
        sample_queries = [
            "What is the Battle of Waterloo?",
            "Who was Napoleon Bonaparte?",
            "What infrastructure is defined in the Terraform files?",
            "Explain the relationship between Napoleon and Talleyrand"
        ]
        
        with open("sample_queries.txt", "w") as f:
            f.write("# Sample Queries for Testing\n\n")
            for query in sample_queries:
                f.write(f"- {query}\n")
        
        logger.info("Sample queries saved to sample_queries.txt")
        
        logger.info("\n" + "=" * 60)
        logger.info("INITIALIZATION COMPLETE")
        logger.info("=" * 60)
        logger.info("\nYou can now:")
        logger.info("1. Open web/index.html in your browser")
        logger.info("2. Try the sample queries from sample_queries.txt")
        logger.info("3. Run evaluation: python evaluation.py")
        
        return True

async def main():
    """Main function"""
    initializer = KnowledgeBaseInitializer()
    await initializer.initialize()

if __name__ == "__main__":
    asyncio.run(main())