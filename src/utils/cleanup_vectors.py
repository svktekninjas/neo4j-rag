#!/usr/bin/env python3
"""
Script to cleanup test documents from ChromaDB vector store
"""

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()

def main():
    print("ChromaDB Vector Store Cleanup")
    print("=" * 50)
    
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
    print(f"\nInitial document count in ChromaDB: {initial_count}")
    
    # Get all documents and filter test documents
    results = collection.get()
    
    if results and results.get('ids'):
        ids_to_delete = []
        sources_to_delete = []
        
        # Check metadata for test documents
        for i, doc_id in enumerate(results['ids']):
            metadata = results['metadatas'][i] if results.get('metadatas') else {}
            source = metadata.get('source', '')
            
            if 'test' in source.lower() and '/Users/swaroop/neo4j/test' in source:
                ids_to_delete.append(doc_id)
                sources_to_delete.append(source)
        
        if ids_to_delete:
            print(f"\nFound {len(ids_to_delete)} test documents to delete:")
            for source in set(sources_to_delete):
                print(f"  - {source}")
            
            # Delete the documents
            print("\nDeleting from ChromaDB...")
            collection.delete(ids=ids_to_delete)
            print(f"✓ Deleted {len(ids_to_delete)} test documents from vector store")
        else:
            print("\nNo test documents found in vector store")
    
    # Show final count
    final_count = collection.count()
    print(f"\nFinal document count in ChromaDB: {final_count}")
    print(f"Removed {initial_count - final_count} documents")
    
    print("\n✅ Vector store cleanup completed!")

if __name__ == "__main__":
    main()