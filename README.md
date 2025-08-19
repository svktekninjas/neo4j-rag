# Neo4j RAG Portal

A comprehensive Retrieval-Augmented Generation (RAG) system combining Neo4j graph database with vector embeddings for intelligent information retrieval and generation.

## Features

- 🔍 **Dual Search**: Combines graph-based and vector-based retrieval
- 🕸️ **Knowledge Graph**: Neo4j for entity relationships and graph traversal
- 📊 **Vector Store**: ChromaDB for semantic similarity search
- 🤖 **AI-Powered**: OpenAI GPT-4 for intelligent response generation
- 🏗️ **Infrastructure-Aware**: Specialized entity extraction for Terraform/CloudFormation
- 🌐 **Web Interface**: Interactive UI with graph visualization
- 📚 **Multi-Source Ingestion**: Support for files, folders, Git repos, and websites

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Web UI        │────▶│   Query API     │
│  (Port 8000)    │     │  (Port 5001)    │
└─────────────────┘     └─────────────────┘
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
            ┌─────────────┐       ┌─────────────┐
            │   Neo4j     │       │  ChromaDB   │
            │   Graph DB  │       │Vector Store │
            └─────────────┘       └─────────────┘
                    │                     │
                    └──────────┬──────────┘
                               ▼
                    ┌─────────────────┐
                    │ Knowledge Base  │
                    │  API (Port 5002)│
                    └─────────────────┘
```

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd neo4j
   ```

2. **Setup environment**
   ```bash
   ./bin/setup.sh
   ```

3. **Configure environment variables**
   ```bash
   cp .env.template .env
   # Edit .env with your API keys
   ```

4. **Start services**
   ```bash
   ./launcher.sh
   # Select option 1 to start everything
   ```

5. **Access the application**
   - Web UI: http://localhost:8000
   - Open `web/index.html` in your browser

## Project Structure

```
neo4j/
├── src/
│   ├── api/              # API services
│   │   ├── kb_api.py     # Knowledge Base API
│   │   └── query_api.py  # Query processing API
│   └── utils/            # Utility scripts
├── web/                  # Web interface
├── bin/                  # Executable scripts
├── docs/                 # Documentation
├── tests/                # Test files
└── logs/                 # Application logs
```

## Key Components

### Knowledge Base API (Port 5002)
- Document ingestion and processing
- Entity extraction and relationship mapping
- Graph database management
- Vector embedding generation

### Query API (Port 5001)
- RAG query processing
- Hybrid search (graph + vector)
- Context retrieval and ranking
- Response generation with GPT-4

### Web Interface
- Interactive query interface
- Knowledge base management
- Graph visualization
- Query history tracking

## Entity Extraction

The system includes specialized extractors for:
- **Terraform**: Resources, variables, modules, outputs
- **CloudFormation**: Resources, parameters, references
- **AWS Services**: Automatic service detection and categorization
- **Infrastructure Components**: Networks, security, compute, storage

## Requirements

- Python 3.8+
- Neo4j 4.0+ (Community or Enterprise)
- Redis (optional, for caching)
- OpenAI API key

## Installation

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for detailed installation instructions.

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Quick Start Guide](docs/QUICKSTART.md)
- [Project Structure](docs/PROJECT_STRUCTURE.md)
- [Binary Usage](docs/BIN_USAGE.md)

## API Endpoints

### Query API (Port 5001)
- `POST /api/query` - Process RAG queries
- `GET /api/cache` - Get query history
- `GET /health` - Health check

### Knowledge Base API (Port 5002)
- `POST /api/kb/ingest/file` - Ingest single file
- `POST /api/kb/ingest/folder` - Ingest folder
- `POST /api/kb/ingest/git` - Ingest Git repository
- `POST /api/kb/ingest/website` - Crawl website
- `GET /api/kb/stats` - Get KB statistics
- `GET /api/kb/graph` - Get graph data for visualization
- `GET /health` - Health check

## License

Apache License 2.0 - See [LICENSE](LICENSE) file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions, please open an issue on GitHub.