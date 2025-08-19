#!/bin/bash

# RAG Portal Launcher
# Main entry point for the application

clear

echo "╔════════════════════════════════════════╗"
echo "║     RAG Portal with Neo4j Graph       ║"
echo "║        (Local Neo4j Installation)      ║"
echo "╚════════════════════════════════════════╝"
echo ""
echo "Select an option:"
echo ""
echo "  1) Start Everything (Neo4j + Services + Web)"
echo "  2) Start Neo4j Database Only (Local)"
echo "  3) Start API Services Only"
echo "  4) Initialize Knowledge Base"
echo "  5) Test Neo4j Connection"
echo "  6) Run Evaluation Suite"
echo "  7) Open Web Interface"
echo "  8) Stop All Services"
echo "  9) Exit"
echo ""
read -p "Enter your choice (1-9): " choice

case $choice in
    1)
        /Users/swaroop/neo4j/bin/start-all
        ;;
    2)
        /Users/swaroop/neo4j/bin/start-neo4j
        ;;
    3)
        /Users/swaroop/neo4j/bin/start-services
        ;;
    4)
        /Users/swaroop/neo4j/bin/init-kb
        ;;
    5)
        /Users/swaroop/neo4j/bin/test-connection
        ;;
    6)
        /Users/swaroop/neo4j/bin/run-evaluation
        ;;
    7)
        /Users/swaroop/neo4j/bin/open-web
        ;;
    8)
        /Users/swaroop/neo4j/bin/stop-services
        ;;
    9)
        echo "Goodbye!"
        exit 0
        ;;
    *)
        echo "Invalid choice. Please run again and select 1-9."
        exit 1
        ;;
esac