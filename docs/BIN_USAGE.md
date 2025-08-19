# Bin Directory - Executable Scripts

All executable scripts are organized in the `/Users/swaroop/neo4j/bin/` directory for easy access.

## Quick Start

### Main Launcher (Interactive Menu)
```bash
cd /Users/swaroop/neo4j
./launcher.sh
```

### Direct Commands

| Command | Description |
|---------|-------------|
| `bin/start-all` | Start everything (Neo4j + Services + Web) |
| `bin/start-neo4j` | Start Neo4j database only |
| `bin/start-services` | Start API services (Query + KB APIs) |
| `bin/init-kb` | Initialize knowledge base with sample data |
| `bin/test-connection` | Test Neo4j database connection |
| `bin/run-evaluation` | Run TruLens evaluation suite |
| `bin/open-web` | Open web interface in browser |
| `bin/stop-services` | Stop all running services |

## Individual Scripts

### 🚀 Startup Scripts

#### `start-all`
Starts the complete stack:
1. Neo4j database (Docker)
2. Query API (port 5001)
3. KB API (port 5002)
4. Opens web interface

```bash
/Users/swaroop/neo4j/bin/start-all
```

#### `start-neo4j`
Starts only the Neo4j database using Docker:
- Creates/starts container `neo4j-local`
- Port 7474 (Browser)
- Port 7687 (Bolt)
- Username: `svktek`
- Password: `Tek@1402Ppkwy`

```bash
/Users/swaroop/neo4j/bin/start-neo4j
```

#### `start-services`
Starts the Python API services:
- Query API on port 5001
- Knowledge Base API on port 5002

```bash
/Users/swaroop/neo4j/bin/start-services
```

### 🔧 Management Scripts

#### `init-kb`
Initializes the knowledge base:
- Loads data from cloned repository
- Processes Terraform files
- Creates graph structure
- Generates sample queries

```bash
/Users/swaroop/neo4j/bin/init-kb
```

#### `test-connection`
Tests Neo4j connection with various URI formats:
- Verifies credentials
- Tests connectivity
- Recommends best URI format

```bash
/Users/swaroop/neo4j/bin/test-connection
```

### 📊 Evaluation

#### `run-evaluation`
Runs the TruLens evaluation suite:
- Tests predefined queries
- Measures relevance and accuracy
- Generates evaluation report

```bash
/Users/swaroop/neo4j/bin/run-evaluation
```

### 🌐 Web Interface

#### `open-web`
Opens the web interface:
- Opens HTML in default browser
- Option to start web server

```bash
/Users/swaroop/neo4j/bin/open-web
```

### 🛑 Shutdown

#### `stop-services`
Stops all running services:
- Stops Python API services
- Optionally stops Neo4j

```bash
/Users/swaroop/neo4j/bin/stop-services
```

## Python Scripts in Bin

| Script | Description |
|--------|-------------|
| `init_knowledge_base.py` | Knowledge base initialization |
| `start_services.py` | Service manager |
| `test_neo4j_connection.py` | Connection tester |

## Legacy Scripts

| Script | Description |
|--------|-------------|
| `setup.sh` | Original interactive setup |
| `run.sh` | Original run script |

## Tips

1. **First Time Setup**:
   ```bash
   ./launcher.sh
   # Choose option 1 (Start Everything)
   ```

2. **Daily Use**:
   ```bash
   bin/start-all  # Start everything
   # ... work ...
   bin/stop-services  # Stop when done
   ```

3. **Testing Only**:
   ```bash
   bin/test-connection  # Test Neo4j
   bin/run-evaluation   # Test RAG system
   ```

4. **Development**:
   ```bash
   bin/start-neo4j      # Start database
   bin/start-services   # Start APIs
   bin/open-web        # Open UI
   ```

## Directory Structure

```
/Users/swaroop/neo4j/
├── launcher.sh          # Main interactive launcher
├── bin/                 # All executable scripts
│   ├── start-all       # Start complete stack
│   ├── start-neo4j     # Start database
│   ├── start-services  # Start APIs
│   ├── init-kb         # Initialize KB
│   ├── test-connection # Test Neo4j
│   ├── run-evaluation  # Run tests
│   ├── open-web        # Open UI
│   ├── stop-services   # Stop everything
│   └── *.py            # Python scripts
├── query_api.py        # Query API service
├── kb_api.py           # KB API service
├── evaluation.py       # Evaluation module
└── web/                # Web interface
```

## Environment Variables

Ensure `.env` file has:
```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=svktek
NEO4J_PASSWORD=Tek@1402Ppkwy
OPENAI_API_KEY=your_key_here
```