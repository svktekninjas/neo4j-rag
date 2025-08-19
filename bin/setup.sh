#!/bin/bash

# RAG Portal Setup Script
# This script helps set up and run the RAG portal

echo "========================================"
echo "RAG Portal with Neo4j Knowledge Graph"
echo "========================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then 
    print_success "Python $python_version found (>= 3.8 required)"
else
    print_error "Python 3.8+ is required. Found: $python_version"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate
print_success "Virtual environment activated"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
print_success "Dependencies installed"

# Check .env file
echo ""
if [ ! -f ".env" ]; then
    print_warning ".env file not found"
    if [ -f ".env.template" ]; then
        cp .env.template .env
        print_success "Created .env from template"
        echo ""
        print_warning "IMPORTANT: Please edit .env and add your:"
        echo "  - OpenAI API key"
        echo "  - Neo4j password"
        echo ""
        read -p "Press Enter after updating .env file..."
    fi
else
    print_success ".env file found"
fi

# Check Neo4j
echo ""
echo "Checking Neo4j connection..."
python3 -c "
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase
load_dotenv()
try:
    driver = GraphDatabase.driver(
        os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        auth=(os.getenv('NEO4J_USERNAME', 'neo4j'), os.getenv('NEO4J_PASSWORD'))
    )
    driver.verify_connectivity()
    driver.close()
    print('Neo4j connection successful')
    exit(0)
except Exception as e:
    print(f'Neo4j connection failed: {e}')
    exit(1)
" 2>/dev/null

if [ $? -eq 0 ]; then
    print_success "Neo4j is accessible"
else
    print_warning "Neo4j is not accessible"
    echo ""
    echo "To start Neo4j with Docker:"
    echo "  docker run -p 7687:7687 -p 7474:7474 \\"
    echo "    -e NEO4J_AUTH=neo4j/your_password \\"
    echo "    neo4j:latest"
    echo ""
    read -p "Continue anyway? (y/n): " continue_choice
    if [ "$continue_choice" != "y" ]; then
        exit 1
    fi
fi

# Menu
echo ""
echo "========================================"
echo "What would you like to do?"
echo "========================================"
echo "1) Start all services"
echo "2) Initialize knowledge base"
echo "3) Run evaluation tests"
echo "4) Open web interface"
echo "5) Stop all services"
echo "6) Exit"
echo ""
read -p "Enter your choice (1-6): " choice

case $choice in
    1)
        echo ""
        echo "Starting services..."
        python3 start_services.py
        ;;
    2)
        echo ""
        echo "Initializing knowledge base..."
        python3 init_knowledge_base.py
        ;;
    3)
        echo ""
        echo "Running evaluation tests..."
        python3 evaluation.py
        ;;
    4)
        echo ""
        echo "Opening web interface..."
        if command -v open &> /dev/null; then
            open web/index.html
        elif command -v xdg-open &> /dev/null; then
            xdg-open web/index.html
        else
            echo "Please open web/index.html in your browser"
        fi
        
        # Also start a simple HTTP server
        echo ""
        echo "Starting web server on http://localhost:8000"
        cd web && python3 -m http.server 8000
        ;;
    5)
        echo ""
        echo "Stopping all services..."
        pkill -f "python.*query_api.py"
        pkill -f "python.*kb_api.py"
        print_success "Services stopped"
        ;;
    6)
        echo "Exiting..."
        exit 0
        ;;
    *)
        print_error "Invalid choice"
        exit 1
        ;;
esac