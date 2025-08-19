#!/usr/bin/env python3
"""
Script to delete nodes and entities from Neo4j database
Handles relationships properly to avoid orphaned nodes
"""

from neo4j import GraphDatabase
import sys

# Neo4j connection details
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "Tek@1402Ppkwy"

def delete_test_documents(driver):
    """Delete all test documents and their relationships"""
    with driver.session() as session:
        # First, let's see what we're about to delete
        result = session.run("""
            MATCH (d:Document)
            WHERE d.source STARTS WITH '/Users/swaroop/neo4j/test'
            RETURN d.source as source, d.id as id
        """)
        
        docs_to_delete = list(result)
        
        if not docs_to_delete:
            print("No test documents found.")
            return
        
        print(f"Found {len(docs_to_delete)} test documents to delete:")
        for doc in docs_to_delete:
            print(f"  - {doc['source']}")
        
        confirm = input("\nDo you want to delete these documents? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Deletion cancelled.")
            return
        
        # Delete the documents and their MENTIONS relationships
        result = session.run("""
            MATCH (d:Document)
            WHERE d.source STARTS WITH '/Users/swaroop/neo4j/test'
            DETACH DELETE d
            RETURN count(d) as deleted_count
        """)
        
        count = result.single()['deleted_count']
        print(f"✓ Deleted {count} test documents and their relationships")

def delete_orphaned_entities(driver):
    """Delete entities that have no relationships"""
    with driver.session() as session:
        # Find orphaned entities (entities with no relationships)
        result = session.run("""
            MATCH (e:Entity)
            WHERE NOT (e)--()
            RETURN e.name as name, e.type as type
        """)
        
        orphaned = list(result)
        
        if not orphaned:
            print("No orphaned entities found.")
            return
        
        print(f"\nFound {len(orphaned)} orphaned entities:")
        for entity in orphaned:
            print(f"  - {entity['type']}: {entity['name']}")
        
        confirm = input("\nDo you want to delete these orphaned entities? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Deletion cancelled.")
            return
        
        # Delete orphaned entities
        result = session.run("""
            MATCH (e:Entity)
            WHERE NOT (e)--()
            DELETE e
            RETURN count(e) as deleted_count
        """)
        
        count = result.single()['deleted_count']
        print(f"✓ Deleted {count} orphaned entities")

def delete_specific_entity(driver, entity_name):
    """Delete a specific entity by name"""
    with driver.session() as session:
        # Check if entity exists and get its relationships
        result = session.run("""
            MATCH (e:Entity {name: $name})
            OPTIONAL MATCH (e)-[r]-()
            RETURN e.type as type, count(r) as rel_count
        """, name=entity_name)
        
        record = result.single()
        if not record:
            print(f"Entity '{entity_name}' not found.")
            return
        
        print(f"Found entity: {record['type']}: {entity_name}")
        print(f"Has {record['rel_count']} relationships")
        
        confirm = input(f"\nDo you want to delete entity '{entity_name}' and its relationships? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Deletion cancelled.")
            return
        
        # Delete the entity and its relationships
        result = session.run("""
            MATCH (e:Entity {name: $name})
            DETACH DELETE e
            RETURN count(e) as deleted_count
        """, name=entity_name)
        
        count = result.single()['deleted_count']
        print(f"✓ Deleted entity '{entity_name}' and its relationships")

def delete_documents_by_source(driver, source_path):
    """Delete documents from a specific source"""
    with driver.session() as session:
        # Check documents from this source
        result = session.run("""
            MATCH (d:Document {source: $source})
            RETURN count(d) as count
        """, source=source_path)
        
        count = result.single()['count']
        if count == 0:
            print(f"No documents found from source: {source_path}")
            return
        
        print(f"Found {count} documents from source: {source_path}")
        
        confirm = input(f"\nDo you want to delete all documents from '{source_path}'? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Deletion cancelled.")
            return
        
        # Delete documents from this source
        result = session.run("""
            MATCH (d:Document {source: $source})
            DETACH DELETE d
            RETURN count(d) as deleted_count
        """, source=source_path)
        
        count = result.single()['deleted_count']
        print(f"✓ Deleted {count} documents from {source_path}")

def show_statistics(driver):
    """Show current database statistics"""
    with driver.session() as session:
        result = session.run("""
            MATCH (d:Document)
            WITH count(d) as doc_count
            MATCH (e:Entity)
            WITH doc_count, count(e) as entity_count
            MATCH ()-[r]->()
            RETURN doc_count, entity_count, count(r) as rel_count
        """)
        
        stats = result.single()
        print("\n=== Current Database Statistics ===")
        print(f"Documents: {stats['doc_count']}")
        print(f"Entities: {stats['entity_count']}")
        print(f"Relationships: {stats['rel_count']}")

def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    try:
        print("Neo4j Node Deletion Tool")
        print("=" * 50)
        
        # Show current statistics
        show_statistics(driver)
        
        print("\n" + "=" * 50)
        print("Options:")
        print("1. Delete all test documents")
        print("2. Delete orphaned entities")
        print("3. Delete specific entity by name")
        print("4. Delete documents by source path")
        print("5. Delete test documents and cleanup orphaned entities")
        print("6. Exit")
        
        choice = input("\nSelect option (1-6): ")
        
        if choice == '1':
            delete_test_documents(driver)
        elif choice == '2':
            delete_orphaned_entities(driver)
        elif choice == '3':
            entity_name = input("Enter entity name to delete: ")
            delete_specific_entity(driver, entity_name)
        elif choice == '4':
            source_path = input("Enter source path: ")
            delete_documents_by_source(driver, source_path)
        elif choice == '5':
            delete_test_documents(driver)
            delete_orphaned_entities(driver)
        elif choice == '6':
            print("Exiting...")
            return
        else:
            print("Invalid option")
        
        # Show updated statistics
        print("\n" + "=" * 50)
        show_statistics(driver)
        
    finally:
        driver.close()

if __name__ == "__main__":
    main()