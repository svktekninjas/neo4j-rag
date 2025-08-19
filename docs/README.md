# RAG Portal with Neo4j Knowledge Graph

A comprehensive Retrieval-Augmented Generation (RAG) system that combines Neo4j graph database, vector embeddings, and OpenAI LLMs to provide intelligent query responses with knowledge graph context.

**Project Location**: `/Users/swaroop/neo4j/`

## Features

- **Dual RAG Architecture**: Combines graph-based and vector-based retrieval
- **Neo4j Knowledge Graph**: Stores entities, relationships, and document nodes
- **Vector Store**: ChromaDB for semantic similarity search
- **OpenAI Integration**: Uses GPT-4 for response generation
- **Query History**: Tracks and stores all queries and responses
- **Knowledge Base Sync**: Ability to sync query history back to knowledge base
- **Web Interface**: Interactive UI for queries and knowledge management
- **Multiple Data Sources**: Support for files, folders, Git repos, and websites
- **TruLens Evaluation**: Built-in evaluation framework for RAG performance
- **Entity Extraction**: Automatic extraction of entities and relationships

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Web Interface │────▶│   Query API     │
│  (index.html)   │     │   (Port 5001)   │
└─────────────────┘     └─────────────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │     Neo4j Graph     │
                    │   Vector Store      │
                    │    OpenAI LLM       │
                    └─────────────────────┘
                               ▲
                               │
┌─────────────────┐     ┌─────────────────┐
│ Knowledge Base  │────▶│     KB API      │
│   Management    │     │   (Port 5002)   │
└─────────────────┘     └─────────────────┘
```

## Prerequisites

- Python 3.8+
- Neo4j Database (running on default port 7687)
- OpenAI API Key
- Redis (optional, for session caching)

## Installation

### 1. Navigate to project directory and create virtual environment

```bash
cd /Users/swaroop/neo4j
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Copy the template and update with your credentials:

```bash
cp .env.template .env
```

Edit `.env` and add:
- `OPENAI_API_KEY`: Your OpenAI API key
- `NEO4J_PASSWORD`: Your Neo4j database password
- Other configuration as needed

### 4. Start Neo4j

Make sure Neo4j is running:

```bash
# If using Docker
docker run -p 7687:7687 -p 7474:7474 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest

# Or start your local Neo4j instance
```

### 5. Start services

```bash
cd /Users/swaroop/neo4j
python start_services.py
```

This will start:
- Query API on port 5001
- Knowledge Base API on port 5002

### 6. Initialize knowledge base

```bash
cd /Users/swaroop/neo4j
python init_knowledge_base.py
```

This will:
- Load data from the cloned Knowledge-Graph-for-RAG repository
- Process Terraform files from /Users/swaroop/TF
- Create initial graph nodes and relationships
- Generate sample queries

### 7. Open web interface

Open the web interface directly:

```bash
open /Users/swaroop/neo4j/web/index.html
```

Or serve it with a web server:

```bash
cd /Users/swaroop/neo4j/web
python -m http.server 8000
# Then open http://localhost:8000
```

## Usage

### Web Interface

1. **Home Page**: Enter queries to get AI responses
2. **History Page**: View query history and sync to knowledge base
3. **Knowledge Base Page**: Ingest new data sources

### API Endpoints

#### Query API (Port 5001)

- `POST /api/query`: Process user query
  ```json
  {
    "query": "What is the Battle of Waterloo?",
    "use_knowledge_base": true,
    "use_graph": true
  }
  ```

- `GET /api/cache`: Get query history
- `GET /health`: Health check

#### Knowledge Base API (Port 5002)

- `POST /api/kb/ingest/file`: Ingest single file
- `POST /api/kb/ingest/folder`: Ingest folder
- `POST /api/kb/ingest/git`: Clone and ingest repository
- `POST /api/kb/ingest/website`: Crawl and ingest website
- `POST /api/kb/sync-cache`: Sync query cache to KB
- `GET /api/kb/stats`: Get KB statistics
- `GET /health`: Health check

### Evaluation

Run the TruLens evaluation suite:

```bash
cd /Users/swaroop/neo4j
python evaluation.py
```

This will:
- Run predefined test queries
- Measure relevance, groundedness, and completeness
- Generate evaluation report
- Save results to CSV and JSON

## Project Structure

```
/Users/swaroop/neo4j/
├── query_api.py           # Query processing service
├── kb_api.py             # Knowledge base management service
├── evaluation.py         # TruLens evaluation module
├── start_services.py     # Service manager
├── init_knowledge_base.py # KB initialization
├── setup.sh              # Interactive setup script
├── run.sh                # Quick run script
├── requirements.txt      # Python dependencies
├── .env                  # Configuration (create from template)
├── .env.template        # Environment template
├── README.md            # This file
├── QUICKSTART.md        # Quick start guide
├── venv/                # Python virtual environment
├── web/                 # Web interface
│   ├── index.html       # Main web UI
│   ├── AI_Definitive_transparent_white.png
│   └── logo-placeholder.html
├── Knowledge-Graph-for-RAG-using-Neo4j/  # Cloned repo with sample data
└── chroma_db/          # Vector store persistence (created on first run)
```

## Configuration

Key environment variables in `.env`:

- `OPENAI_API_KEY`: OpenAI API key
- `OPENAI_MODEL`: Model to use (default: gpt-4-turbo-preview)
- `NEO4J_URI`: Neo4j connection URI
- `NEO4J_PASSWORD`: Neo4j password
- `REDIS_HOST`: Redis host (optional)
- `MAX_CHUNK_SIZE`: Document chunk size
- `TOP_K_RESULTS`: Number of similar documents to retrieve
- `ENABLE_TRULENS`: Enable evaluation metrics

## Extending the System

### Adding New Data Sources

1. Implement loader in `kb_api.py`
2. Add ingestion endpoint
3. Update web interface

### Custom Entity Extraction

Modify `extract_entities_and_relations()` in `kb_api.py` to:
- Add new entity types
- Define custom relationship patterns
- Integrate NLP libraries (spaCy, NLTK)

### Evaluation Metrics

Add custom metrics in `evaluation.py`:
- Define new feedback functions
- Add test cases
- Customize scoring

## Troubleshooting

### Neo4j Connection Issues
- Verify Neo4j is running: `neo4j status`
- Check credentials in `.env`
- Ensure ports 7687 and 7474 are available

### OpenAI API Errors
- Verify API key in `.env`
- Check rate limits
- Monitor token usage

### Port Already in Use
- Check running processes: `lsof -i :5001`
- Kill existing process or change port in `.env`

### Memory Issues
- Reduce `MAX_CHUNK_SIZE`
- Limit `TOP_K_RESULTS`
- Use Redis for caching

## Performance Optimization

1. **Caching**: Enable Redis for query caching
2. **Batch Processing**: Use async operations for bulk ingestion
3. **Index Optimization**: Create Neo4j indexes for frequently queried properties
4. **Vector Store**: Periodically optimize ChromaDB collection

## Security Considerations

- Store API keys securely (use environment variables)
- Implement authentication for production
- Sanitize user inputs
- Use HTTPS in production
- Limit file upload sizes
- Validate file types

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Run evaluation tests
5. Submit pull request

## License

MIT License - See LICENSE file for details

## Support

For issues or questions:
- Check the troubleshooting section
- Review logs in `/Users/swaroop/neo4j/query_api.log` and `/Users/swaroop/neo4j/kb_api.log`
- Run the setup script for guided configuration: `./setup.sh`

## Acknowledgments

- Built on the Knowledge-Graph-for-RAG-using-Neo4j repository
- Uses OpenAI GPT models
- Powered by Neo4j graph database
- TruLens for evaluation framework