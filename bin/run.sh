#!/bin/bash

# Navigate to neo4j directory and run setup
cd "$(dirname "$0")"

echo "Starting Neo4j RAG Portal..."
echo "Working directory: $(pwd)"

# Run the setup script
./setup.sh