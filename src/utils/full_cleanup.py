#!/usr/bin/env python3
"""
Script to delete ALL documents and entities from Neo4j and ChromaDB
"""

from neo4j import GraphDatabase
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()

# Neo4j connection details
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "Tek@1402Ppkwy"

def main():
    print("FULL DATABASE CLEANUP")
    print("=" * 70)
    print("WARNING: This will delete ALL documents, entities, and vectors!")
    print("=" * 70)
    
    # Neo4j cleanup
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    try:
        with driver.session() as session:
            # Show initial statistics
            result = session.run("""
                MATCH (n)
                WITH labels(n) as label_list, count(n) as count
                UNWIND label_list as label
                RETURN label, sum(count) as total
                ORDER BY label
            """)
            
            print("\n=== Before Cleanup - Neo4j ===")
            for record in result:
                print(f"{record['label']:30} | {record['total']} nodes")
            
            # Count relationships
            result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            rel_count = result.single()['count']
            print(f"{'Relationships':30} | {rel_count}")
            
            # Delete ALL Document nodes and their relationships
            print("\n=== Deleting All Documents ===")
            result = session.run("""
                MATCH (d:Document)
                DETACH DELETE d
                RETURN count(d) as deleted_count
            """)
            doc_count = result.single()['deleted_count']
            print(f"✓ Deleted {doc_count} Document nodes")
            
            # Delete ALL Entity nodes and their relationships
            print("\n=== Deleting All Entity Nodes ===")
            entity_types = [
                'Entity', 'TerraformResource', 'TerraformVariable', 
                'TerraformModule', 'TerraformOutput', 'AWSService',
                'CloudFormationResource', 'CloudFormationParameter',
                'CloudFormationReference', 'CloudFormationResourceType',
                'NetworkComponent', 'SecurityComponent', 'ComputeComponent',
                'StorageComponent', 'DataComponent'
            ]
            
            total_deleted = 0
            for entity_type in entity_types:
                result = session.run(f"""
                    MATCH (e:{entity_type})
                    DETACH DELETE e
                    RETURN count(e) as deleted_count
                """)
                count = result.single()['deleted_count']
                if count > 0:
                    print(f"  ✓ Deleted {count} {entity_type} nodes")
                    total_deleted += count
            
            print(f"\nTotal entities deleted: {total_deleted}")
            
            # Show final Neo4j statistics
            result = session.run("MATCH (n) RETURN count(n) as count")
            final_count = result.single()['count']
            print(f"\n=== After Cleanup - Neo4j ===")
            print(f"Remaining nodes: {final_count}")
            
    finally:
        driver.close()
    
    # ChromaDB cleanup
    print("\n" + "=" * 70)
    print("=== ChromaDB Vector Store Cleanup ===")
    print("=" * 70)
    
    try:
        # Initialize embeddings and vector store
        embeddings = OpenAIEmbeddings(
            model=os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
        )
        
        vector_store = Chroma(
            collection_name='knowledge_base',
            embedding_function=embeddings,
            persist_directory='./chroma_db'
        )
        
        # Get the collection
        collection = vector_store._collection
        
        # Show current count
        initial_count = collection.count()
        print(f"Initial document count in ChromaDB: {initial_count}")
        
        if initial_count > 0:
            # Get all document IDs
            results = collection.get()
            
            if results and results.get('ids'):
                all_ids = results['ids']
                
                print(f"Deleting {len(all_ids)} documents from ChromaDB...")
                
                # Delete all documents
                collection.delete(ids=all_ids)
                
                print(f"✓ Deleted {len(all_ids)} documents from vector store")
        
        # Show final count
        final_count = collection.count()
        print(f"Final document count in ChromaDB: {final_count}")
        
    except Exception as e:
        print(f"Error cleaning ChromaDB: {e}")
    
    print("\n" + "=" * 70)
    print("✅ FULL CLEANUP COMPLETED!")
    print("=" * 70)
    print("\nThe database is now empty and ready for fresh data ingestion.")

if __name__ == "__main__":
    main()