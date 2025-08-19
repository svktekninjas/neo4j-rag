#!/usr/bin/env python3
"""
Test Neo4j Aura connection with different URI formats
"""

import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()

# Get credentials
username = os.getenv("NEO4J_USERNAME", "neo4j")
password = os.getenv("NEO4J_PASSWORD")

if not password:
    print("Error: NEO4J_PASSWORD not set in .env")
    exit(1)

# Extract the instance ID from the current URI
current_uri = os.getenv("NEO4J_URI")
print(f"Current URI in .env: {current_uri}")

# Extract instance ID (f75cb50b)
instance_id = "f75cb50b"

# Test different URI formats for Neo4j Aura
test_configs = [
    {
        "name": "Neo4j+s (Recommended for Aura)",
        "uri": f"neo4j+s://{instance_id}.databases.neo4j.io",
        "description": "Secure Neo4j protocol for cloud instances"
    },
    {
        "name": "Bolt+s with port",
        "uri": f"bolt+s://{instance_id}.databases.neo4j.io:7687",
        "description": "Secure Bolt protocol with explicit port"
    },
    {
        "name": "Neo4j without SSL (not recommended for Aura)",
        "uri": f"neo4j://{instance_id}.databases.neo4j.io",
        "description": "Plain Neo4j protocol - may fail on Aura"
    }
]

print("\n" + "="*60)
print("Testing Neo4j Aura Connection")
print("="*60)

for config in test_configs:
    print(f"\n{config['name']}")
    print(f"URI: {config['uri']}")
    print(f"Description: {config['description']}")
    print("-" * 40)
    
    try:
        driver = GraphDatabase.driver(
            config["uri"],
            auth=(username, password)
        )
        
        # Try to verify connectivity
        driver.verify_connectivity()
        
        # If successful, run a simple query
        with driver.session() as session:
            result = session.run("RETURN 1 as test")
            record = result.single()
            if record and record["test"] == 1:
                print("✅ SUCCESS: Connection established and query executed!")
                print(f"   Recommended URI: {config['uri']}")
            
        driver.close()
        
    except Exception as e:
        print(f"❌ FAILED: {str(e)[:200]}")

print("\n" + "="*60)
print("RECOMMENDATION:")
print("="*60)
print("For Neo4j Aura, use: neo4j+s://f75cb50b.databases.neo4j.io")
print("Update your .env file with:")
print("NEO4J_URI=neo4j+s://f75cb50b.databases.neo4j.io")