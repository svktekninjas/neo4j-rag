#!/usr/bin/env python3
"""
Service Startup Script
Manages the startup of all RAG portal services
"""

import os
import sys
import subprocess
import time
import signal
import logging
from pathlib import Path
from typing import List, Dict
import psutil
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class ServiceManager:
    """Manages RAG portal services"""
    
    def __init__(self):
        self.services = []
        self.processes = {}
        
        # Service definitions
        self.service_configs = [
            {
                "name": "Query API",
                "command": ["python", "src/api/query_api.py"],
                "port": int(os.getenv("QUERY_API_PORT", 5001)),
                "health_endpoint": "/health"
            },
            {
                "name": "Knowledge Base API",
                "command": ["python", "src/api/kb_api.py"],
                "port": int(os.getenv("KB_API_PORT", 5002)),
                "health_endpoint": "/health"
            }
        ]
        
        # Register signal handlers
        signal.signal(signal.SIGINT, self.shutdown_handler)
        signal.signal(signal.SIGTERM, self.shutdown_handler)
    
    def check_dependencies(self) -> bool:
        """Check if all dependencies are available"""
        checks_passed = True
        
        # Check Python version
        if sys.version_info < (3, 8):
            logger.error("Python 3.8+ is required")
            checks_passed = False
        
        # Check .env file
        if not Path(".env").exists():
            logger.warning(".env file not found. Creating from template...")
            if Path(".env.template").exists():
                subprocess.run(["cp", ".env.template", ".env"])
                logger.info("Created .env file from template. Please update with your API keys.")
                checks_passed = False
            else:
                logger.error(".env.template not found")
                checks_passed = False
        
        # Check if Neo4j is running
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(
                os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                auth=(os.getenv("NEO4J_USERNAME", "neo4j"), os.getenv("NEO4J_PASSWORD", ""))
            )
            driver.verify_connectivity()
            driver.close()
            logger.info("✓ Neo4j is running")
        except Exception as e:
            logger.warning(f"Neo4j not accessible: {e}")
            logger.info("Please ensure Neo4j is running and configured in .env")
        
        # Check if Redis is running (optional)
        try:
            import redis
            r = redis.Redis(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", 6379))
            )
            r.ping()
            logger.info("✓ Redis is running")
        except:
            logger.warning("Redis not accessible (optional - will use in-memory cache)")
        
        # Check OpenAI API key
        if not os.getenv("OPENAI_API_KEY"):
            logger.error("OPENAI_API_KEY not set in .env file")
            checks_passed = False
        else:
            logger.info("✓ OpenAI API key configured")
        
        return checks_passed
    
    def install_dependencies(self):
        """Install Python dependencies"""
        logger.info("Installing Python dependencies...")
        
        # Activate virtual environment if it exists
        venv_path = Path("venv")
        if venv_path.exists():
            if sys.platform == "win32":
                pip_path = venv_path / "Scripts" / "pip"
            else:
                pip_path = venv_path / "bin" / "pip"
            
            subprocess.run([str(pip_path), "install", "-r", "requirements.txt"])
        else:
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        logger.info("Dependencies installed")
    
    def is_port_in_use(self, port: int) -> bool:
        """Check if a port is already in use"""
        for conn in psutil.net_connections():
            if conn.laddr.port == port and conn.status == 'LISTEN':
                return True
        return False
    
    def start_service(self, config: Dict) -> bool:
        """Start a single service"""
        name = config["name"]
        port = config["port"]
        
        # Check if port is already in use
        if self.is_port_in_use(port):
            logger.warning(f"Port {port} is already in use for {name}")
            return False
        
        logger.info(f"Starting {name} on port {port}...")
        
        try:
            # Use virtual environment Python if available
            venv_path = Path("venv")
            if venv_path.exists():
                if sys.platform == "win32":
                    python_path = venv_path / "Scripts" / "python"
                else:
                    python_path = venv_path / "bin" / "python"
                
                command = [str(python_path)] + config["command"][1:]
            else:
                command = config["command"]
            
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.processes[name] = process
            
            # Wait for service to be ready
            time.sleep(3)
            
            # Check health endpoint
            try:
                response = requests.get(f"http://localhost:{port}{config['health_endpoint']}")
                if response.status_code == 200:
                    logger.info(f"✓ {name} started successfully")
                    return True
            except:
                pass
            
            logger.warning(f"{name} started but health check failed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start {name}: {e}")
            return False
    
    def start_all_services(self):
        """Start all services"""
        logger.info("Starting all services...")
        
        for config in self.service_configs:
            self.start_service(config)
        
        logger.info("All services started")
        
        # Print access information
        print("\n" + "=" * 60)
        print("RAG PORTAL SERVICES RUNNING")
        print("=" * 60)
        print(f"Web Interface: http://localhost:8000 (open web/index.html)")
        print(f"Query API: http://localhost:{os.getenv('QUERY_API_PORT', 5001)}")
        print(f"Knowledge Base API: http://localhost:{os.getenv('KB_API_PORT', 5002)}")
        print("\nPress Ctrl+C to stop all services")
        print("=" * 60 + "\n")
    
    def shutdown_handler(self, signum, frame):
        """Handle shutdown signal"""
        logger.info("\nShutting down services...")
        self.stop_all_services()
        sys.exit(0)
    
    def stop_all_services(self):
        """Stop all running services"""
        for name, process in self.processes.items():
            if process.poll() is None:
                logger.info(f"Stopping {name}...")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                logger.info(f"✓ {name} stopped")
    
    def monitor_services(self):
        """Monitor running services"""
        while True:
            time.sleep(10)
            
            for name, process in self.processes.items():
                if process.poll() is not None:
                    logger.warning(f"{name} has stopped unexpectedly")
                    
                    # Try to restart
                    config = next(c for c in self.service_configs if c["name"] == name)
                    if self.start_service(config):
                        logger.info(f"{name} restarted successfully")
    
    def run(self):
        """Main run method"""
        logger.info("RAG Portal Service Manager")
        logger.info("-" * 40)
        
        # Check dependencies
        if not self.check_dependencies():
            logger.error("Dependency checks failed. Please fix the issues above.")
            
            # Ask if user wants to install dependencies
            response = input("\nInstall Python dependencies? (y/n): ")
            if response.lower() == 'y':
                self.install_dependencies()
            else:
                sys.exit(1)
        
        # Start services
        self.start_all_services()
        
        # Monitor services
        try:
            self.monitor_services()
        except KeyboardInterrupt:
            self.shutdown_handler(None, None)

if __name__ == "__main__":
    manager = ServiceManager()
    manager.run()