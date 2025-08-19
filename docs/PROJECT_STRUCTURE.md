# Project Structure

## Overview
The Neo4j RAG Portal project is organized into a clean, modular structure for better maintainability and scalability.

## Directory Structure

```
/Users/swaroop/neo4j/
│
├── bin/                          # Executable scripts for service management
│   ├── init-kb                   # Initialize knowledge base
│   ├── init_knowledge_base.py    # Python script for KB initialization
│   ├── install-neo4j-local       # Install Neo4j locally
│   ├── open-web                  # Open web interface
│   ├── run-evaluation            # Run evaluation suite
│   ├── run.sh                    # Main run script
│   ├── setup.sh                  # Setup environment
│   ├── start-all                 # Start all services
│   ├── start-neo4j               # Start Neo4j only
│   ├── start-services            # Start API services
│   ├── start_services.py         # Python service manager
│   ├── stop-services             # Stop all services
│   ├── test-connection           # Test Neo4j connection
│   └── test_neo4j_connection.py  # Python connection test
│
├── src/                          # Source code
│   ├── api/                      # API services
│   │   ├── kb_api.py             # Knowledge Base API (Port 5002)
│   │   └── query_api.py          # Query API (Port 5001)
│   │
│   ├── utils/                    # Utility scripts
│   │   ├── cleanup_test_data.py  # Clean test data
│   │   ├── cleanup_vectors.py    # Clean vector store
│   │   ├── delete_nodes.py       # Delete Neo4j nodes
│   │   ├── evaluation.py         # Evaluation suite
│   │   ├── full_cleanup.py       # Full database cleanup
│   │   └── inspect_nodes.py      # Inspect Neo4j nodes
│   │
│   └── config/                   # Configuration files (future use)
│
├── web/                          # Web interface
│   ├── index.html                # Main web UI
│   ├── AI_Definitive_transparent_white.png  # Logo
│   └── logo-placeholder.html     # Logo placeholder
│
├── logs/                         # Log files
│   ├── kb_api.log                # Knowledge Base API logs
│   ├── query_api.log             # Query API logs
│   └── rag_portal.log            # General portal logs
│
├── tests/                        # Test files
│   └── test_terraform.tf         # Sample Terraform test file
│
├── docs/                         # Documentation
│   ├── README.md                 # Main README
│   ├── INSTALLATION.md           # Installation guide
│   ├── QUICKSTART.md             # Quick start guide
│   ├── BIN_USAGE.md              # Binary usage guide
│   └── PROJECT_STRUCTURE.md     # This file
│
├── chroma_db/                    # ChromaDB vector store data
│   └── ...                       # Vector store files
│
├── Knowledge-Graph-for-RAG-using-Neo4j/  # Sample knowledge graph project
│   └── ...                       # Sample data and notebooks
│
├── venv/                         # Python virtual environment
│
├── launcher.sh                   # Main launcher script
├── requirements.txt              # Python dependencies
├── requirements-essential.txt    # Essential dependencies
└── .env                          # Environment variables (not in repo)
```

## Key Components

### 1. API Services
- **Query API** (`src/api/query_api.py`): Handles user queries using RAG
- **Knowledge Base API** (`src/api/kb_api.py`): Manages knowledge base ingestion and graph operations

### 2. Service Management
- **launcher.sh**: Main entry point with interactive menu
- **bin/start-services**: Starts all API services
- **bin/stop-services**: Stops all running services

### 3. Web Interface
- **web/index.html**: Full-featured web UI with:
  - Query interface
  - History tracking
  - Knowledge base management
  - Graph visualization

### 4. Data Storage
- **Neo4j**: Graph database for entity relationships
- **ChromaDB**: Vector store for embeddings
- **Redis** (optional): Session cache

## Usage

### Starting Services
```bash
./launcher.sh  # Interactive menu
# OR
./bin/start-all  # Start everything
```

### Accessing the Application
- Web UI: http://localhost:8000 (open web/index.html)
- Query API: http://localhost:5001
- Knowledge Base API: http://localhost:5002

### Managing Knowledge Base
```bash
./bin/init-kb  # Initialize with sample data
```

### Cleanup Utilities
```bash
python src/utils/full_cleanup.py  # Clean all data
python src/utils/inspect_nodes.py  # Inspect graph nodes
```

## Environment Variables
Configure in `.env` file:
- `NEO4J_URI`: Neo4j connection URI
- `NEO4J_USERNAME`: Neo4j username
- `NEO4J_PASSWORD`: Neo4j password
- `OPENAI_API_KEY`: OpenAI API key
- `QUERY_API_PORT`: Query API port (default: 5001)
- `KB_API_PORT`: Knowledge Base API port (default: 5002)