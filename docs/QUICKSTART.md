# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites
- Python 3.8+
- Neo4j Database
- OpenAI API Key

### Step 1: Navigate to Project and Run Setup
```bash
cd /Users/swaroop/neo4j
./setup.sh
```

### Step 2: Update Configuration
Edit `.env` file and add:
```
OPENAI_API_KEY=your_openai_key_here
NEO4J_PASSWORD=your_neo4j_password_here
```

### Step 3: Start Neo4j
```bash
# Using Docker (recommended)
docker run -p 7687:7687 -p 7474:7474 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest
```

### Step 4: Start Services
```bash
cd /Users/swaroop/neo4j
python start_services.py
```

### Step 5: Initialize Knowledge Base
```bash
cd /Users/swaroop/neo4j
python init_knowledge_base.py
```

### Step 6: Open Web Interface
Open the web interface directly:
```bash
open /Users/swaroop/neo4j/web/index.html
```

Or serve it with a web server:
```bash
cd /Users/swaroop/neo4j/web
python -m http.server 8000
# Open http://localhost:8000
```

## 🎯 Try These Sample Queries

1. "What is the Battle of Waterloo?"
2. "Who was Napoleon Bonaparte?"
3. "Explain the relationship between Napoleon and Talleyrand"
4. "What were the consequences of Napoleon's defeat?"
5. "List the key military leaders at Waterloo"

## 📊 Run Evaluation

Test the system performance:
```bash
cd /Users/swaroop/neo4j
python evaluation.py
```

## 🛠 Troubleshooting

### Neo4j Connection Error
- Ensure Neo4j is running on port 7687
- Check credentials in `.env`

### OpenAI API Error
- Verify your API key in `.env`
- Check your OpenAI account balance

### Port Already in Use
```bash
# Find and kill process
lsof -i :5001
kill -9 <PID>
```

## 📚 Key Files

All files are located in `/Users/swaroop/neo4j/`:

- `query_api.py` - Query processing service (port 5001)
- `kb_api.py` - Knowledge base service (port 5002)
- `evaluation.py` - TruLens evaluation
- `web/index.html` - Web interface
- `.env` - Configuration
- `setup.sh` - Interactive setup script
- `run.sh` - Quick run script

## 🔧 Useful Commands

### Stop All Services
```bash
pkill -f "python.*query_api.py"
pkill -f "python.*kb_api.py"
```

### View Logs
```bash
cd /Users/swaroop/neo4j
tail -f query_api.log
tail -f kb_api.log
```

### Reset Knowledge Base
```bash
cd /Users/swaroop/neo4j
rm -rf chroma_db/
# Then re-initialize
python init_knowledge_base.py
```

## 📈 Monitor Performance

1. Check API health:
   - Query API: http://localhost:5001/health
   - KB API: http://localhost:5002/health

2. View KB statistics:
   - http://localhost:5002/api/kb/stats

3. Neo4j Browser:
   - http://localhost:7474

## 🎉 You're Ready!

The system is now running. Try asking questions through the web interface and explore the knowledge graph capabilities!