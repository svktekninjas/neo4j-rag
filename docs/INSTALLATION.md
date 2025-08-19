# Installation Guide

## System Requirements

- macOS, Linux, or Windows
- Python 3.8 or higher
- 4GB RAM minimum (8GB recommended)
- 2GB free disk space
- Internet connection for API access

## Complete Installation Steps

### 1. Prerequisites Installation

#### Install Python 3.8+
```bash
# macOS (using Homebrew)
brew install python@3.11

# Ubuntu/Debian
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip

# Windows
# Download from https://www.python.org/downloads/
```

#### Install Neo4j

**Option A: Using Docker (Recommended)**
```bash
# Install Docker first if not present
# Then run Neo4j
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password123 \
  neo4j:latest
```

**Option B: Native Installation**
```bash
# macOS
brew install neo4j

# Ubuntu/Debian
wget -O - https://debian.neo4j.com/neotechnology.gpg.key | sudo apt-key add -
echo 'deb https://debian.neo4j.com stable latest' | sudo tee /etc/apt/sources.list.d/neo4j.list
sudo apt update
sudo apt install neo4j

# Start Neo4j
neo4j start
```

#### Install Redis (Optional - for caching)
```bash
# macOS
brew install redis
brew services start redis

# Ubuntu/Debian
sudo apt install redis-server
sudo systemctl start redis
```

### 2. Project Setup

#### Clone or Navigate to Project
```bash
cd /Users/swaroop/neo4j
```

#### Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

#### Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configuration

#### Create Environment File
```bash
cp .env.template .env
```

#### Edit Configuration
Open `.env` in your preferred text editor and update:

```env
# Required Settings
OPENAI_API_KEY=sk-your-api-key-here
NEO4J_PASSWORD=password123  # Match your Neo4j password

# Optional Settings (defaults shown)
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 4. Verify Installation

#### Check Python
```bash
python --version  # Should show 3.8+
```

#### Check Neo4j Connection
```bash
python -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password123'))
driver.verify_connectivity()
print('✓ Neo4j connected successfully')
"
```

#### Check OpenAI API
```bash
python -c "
import openai
import os
from dotenv import load_dotenv
load_dotenv()
openai.api_key = os.getenv('OPENAI_API_KEY')
print('✓ OpenAI API key configured')
"
```

### 5. Initialize the System

#### Start Services
```bash
cd /Users/swaroop/neo4j
python start_services.py
```

You should see:
```
✓ Query API started on port 5001
✓ Knowledge Base API started on port 5002
```

#### Initialize Knowledge Base
```bash
python init_knowledge_base.py
```

This will:
- Load sample data from Knowledge-Graph-for-RAG repository
- Process Terraform files if available
- Create initial graph structure

### 6. Access the System

#### Web Interface
```bash
open /Users/swaroop/neo4j/web/index.html
```

#### API Endpoints
- Query API: http://localhost:5001
- KB API: http://localhost:5002
- Neo4j Browser: http://localhost:7474

## Troubleshooting Installation

### Python Version Issues
```bash
# Install pyenv for Python version management
curl https://pyenv.run | bash
pyenv install 3.11.0
pyenv local 3.11.0
```

### Permission Errors
```bash
# Fix permissions
chmod +x setup.sh run.sh start_services.py init_knowledge_base.py
```

### Neo4j Won't Start
```bash
# Check if port is in use
lsof -i :7687

# Kill existing process
kill -9 <PID>

# Restart Neo4j
docker restart neo4j
```

### Missing Dependencies
```bash
# Reinstall all dependencies
pip install --force-reinstall -r requirements.txt
```

### OpenAI API Issues
1. Verify API key is valid
2. Check account has credits
3. Ensure no rate limiting

## Advanced Configuration

### Using Different Models
Edit `.env`:
```env
OPENAI_MODEL=gpt-4-turbo-preview  # or gpt-3.5-turbo for faster/cheaper
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

### Adjusting Performance
Edit `.env`:
```env
MAX_CHUNK_SIZE=1000  # Smaller for less memory usage
CHUNK_OVERLAP=200
TOP_K_RESULTS=5  # Number of similar documents to retrieve
MAX_TOKENS=2000  # Response length limit
```

### Production Settings
Edit `.env`:
```env
DEBUG_MODE=false
LOG_LEVEL=WARNING
ENABLE_TRULENS=false  # Disable evaluation in production
```

## Verification Checklist

- [ ] Python 3.8+ installed
- [ ] Virtual environment created and activated
- [ ] All dependencies installed via pip
- [ ] Neo4j running and accessible
- [ ] OpenAI API key configured
- [ ] .env file created and configured
- [ ] Services start without errors
- [ ] Web interface loads correctly
- [ ] Sample query returns response

## Next Steps

1. Read the [Quick Start Guide](QUICKSTART.md)
2. Try sample queries in the web interface
3. Ingest your own data via the Knowledge Base page
4. Run evaluation with `python evaluation.py`
5. Review the [main README](README.md) for detailed usage

## Support

If you encounter issues:
1. Check error logs: `tail -f *.log`
2. Verify all services are running: `python start_services.py`
3. Ensure .env is properly configured
4. Restart all services: `./setup.sh`