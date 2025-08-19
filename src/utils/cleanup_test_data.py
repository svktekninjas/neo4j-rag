#!/usr/bin/env python3
"""
Script to cleanup test documents and orphaned entities from Neo4j
"""

from neo4j import GraphDatabase

# Neo4j connection details
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "Tek@1402Ppkwy"

def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    try:
        with driver.session() as session:
            print("Neo4j Test Data Cleanup")
            print("=" * 50)
            
            # Show initial statistics
            result = session.run("""
                MATCH (d:Document)
                WITH count(d) as doc_count
                MATCH (e:Entity)
                WITH doc_count, count(e) as entity_count
                MATCH ()-[r]->()
                RETURN doc_count, entity_count, count(r) as rel_count
            """)
            
            stats = result.single()
            print("\n=== Before Cleanup ===")
            print(f"Documents: {stats['doc_count']}")
            print(f"Entities: {stats['entity_count']}")
            print(f"Relationships: {stats['rel_count']}")
            
            # Find test documents
            print("\n=== Finding Test Documents ===")
            result = session.run("""
                MATCH (d:Document)
                WHERE d.source STARTS WITH '/Users/swaroop/neo4j/test'
                RETURN d.source as source, d.id as id
            """)
            
            test_docs = list(result)
            print(f"Found {len(test_docs)} test documents:")
            for doc in test_docs:
                print(f"  - {doc['source']}")
            
            # Delete test documents
            if test_docs:
                print("\nDeleting test documents...")
                result = session.run("""
                    MATCH (d:Document)
                    WHERE d.source STARTS WITH '/Users/swaroop/neo4j/test'
                    DETACH DELETE d
                    RETURN count(d) as deleted_count
                """)
                
                count = result.single()['deleted_count']
                print(f"✓ Deleted {count} test documents and their relationships")
            
            # Find and delete orphaned entities
            print("\n=== Finding Orphaned Entities ===")
            result = session.run("""
                MATCH (e:Entity)
                WHERE NOT (e)--()
                RETURN e.name as name, e.type as type
            """)
            
            orphaned = list(result)
            if orphaned:
                print(f"Found {len(orphaned)} orphaned entities:")
                for entity in orphaned[:10]:  # Show first 10
                    print(f"  - {entity['type']}: {entity['name']}")
                if len(orphaned) > 10:
                    print(f"  ... and {len(orphaned) - 10} more")
                
                print("\nDeleting orphaned entities...")
                result = session.run("""
                    MATCH (e:Entity)
                    WHERE NOT (e)--()
                    DELETE e
                    RETURN count(e) as deleted_count
                """)
                
                count = result.single()['deleted_count']
                print(f"✓ Deleted {count} orphaned entities")
            else:
                print("No orphaned entities found.")
            
            # Show final statistics
            result = session.run("""
                MATCH (d:Document)
                WITH count(d) as doc_count
                MATCH (e:Entity)
                WITH doc_count, count(e) as entity_count
                MATCH ()-[r]->()
                RETURN doc_count, entity_count, count(r) as rel_count
            """)
            
            stats = result.single()
            print("\n=== After Cleanup ===")
            print(f"Documents: {stats['doc_count']}")
            print(f"Entities: {stats['entity_count']}")
            print(f"Relationships: {stats['rel_count']}")
            
            print("\n✅ Cleanup completed successfully!")
            
    finally:
        driver.close()

if __name__ == "__main__":
    main()