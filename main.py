"""Main application entry point for the biomedical landscape analyzer.

This application provides a comprehensive system for biomedical literature analysis with:

Core Features:
- Expert advisory system with AI-powered research planning
- Interactive input forms for PICO framework collection  
- Conversational refinement of research requirements
- PubMed literature search and analysis
- Automated data extraction and synthesis
- Comprehensive reporting and export capabilities

Architecture:
- FastAPI backend with REST API endpoints
- Streamlit web interface for user interaction
- Groq LLM integration for expert recommendations
- ChromaDB for vector storage and memory
- Multi-agent system for specialized analysis tasks

Usage:
    python main.py run --mode full    # Start both API and UI
    python main.py run --mode api     # API server only
    python main.py run --mode ui      # Web interface only
    python main.py health            # System health check
    python main.py setup             # Environment setup
    python main.py create-env        # Generate sample .env file
"""

import asyncio
import argparse
import sys
import logging
from pathlib import Path
from typing import Optional

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import after path setup
from config.settings import settings
from utils.logging import setup_logging
from utils.exceptions import BiomedicalAnalyzerError, ConfigurationError


def setup_environment():
    """Set up the application environment."""
    try:
        # Initialize logging
        setup_logging(
            log_level=settings.log_level,
            log_to_file=True,
            log_to_console=True
        )
        
        logger = logging.getLogger(__name__)
        logger.info("Starting Biomedical Landscape Analyzer")
        logger.info(f"Project root: {project_root}")
        logger.info(f"Log level: {settings.log_level}")
        
        # Verify required directories exist
        required_dirs = [
            settings.data_dir,
            settings.logs_dir,
            settings.exports_dir
        ]
        
        for directory in required_dirs:
            if not directory.exists():
                directory.mkdir(parents=True, exist_ok=True)
                logger.info(f"Created directory: {directory}")
        
        # Verify required environment variables
        required_env_vars = ["groq_api_key"]
        missing_vars = []
        
        for var in required_env_vars:
            if not getattr(settings, var, None):
                missing_vars.append(var.upper())
        
        if missing_vars:
            raise ConfigurationError(
                f"Missing required environment variables: {', '.join(missing_vars)}. "
                "Please check your .env file or environment setup."
            )
        
        logger.info("Environment setup completed successfully")
        return True
        
    except Exception as e:
        print(f"Failed to set up environment: {e}")
        return False


async def run_api_server():
    """Run the FastAPI server."""
    try:
        import uvicorn
        from api.main import app
        
        logger = logging.getLogger(__name__)
        logger.info(f"Starting FastAPI server on {settings.fastapi_host}:{settings.fastapi_port}")
        
        # Run the server
        config = uvicorn.Config(
            app,
            host=settings.fastapi_host,
            port=settings.fastapi_port,
            log_level=settings.log_level.lower(),
            reload=False  # Set to True for development
        )
        
        server = uvicorn.Server(config)
        await server.serve()
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to start API server: {e}")
        raise


def run_streamlit_ui():
    """Run the Streamlit UI."""
    try:
        import subprocess
        import os
        
        logger = logging.getLogger(__name__)
        logger.info(f"Starting Streamlit UI on port {settings.streamlit_server_port}")
        
        # Set environment variables for Streamlit
        env = os.environ.copy()
        env.update({
            'STREAMLIT_SERVER_PORT': str(settings.streamlit_server_port),
            'STREAMLIT_SERVER_ADDRESS': '0.0.0.0',
            'STREAMLIT_BROWSER_GATHER_USAGE_STATS': 'false',
            'STREAMLIT_SERVER_HEADLESS': 'true'
        })
        
        # Run Streamlit
        cmd = [
            sys.executable, 
            "-m", "streamlit", "run", 
            str(project_root / "ui" / "main.py"),
            "--server.port", str(settings.streamlit_server_port),
            "--server.address", "0.0.0.0",
            "--browser.gatherUsageStats", "false"
        ]
        
        subprocess.run(cmd, env=env)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to start Streamlit UI: {e}")
        raise


async def run_full_application():
    """Run both API server and UI concurrently."""
    try:
        logger = logging.getLogger(__name__)
        logger.info("Starting full application (API + UI)")
        
        # Start API server in background
        api_task = asyncio.create_task(run_api_server())
        
        # Give API server time to start
        await asyncio.sleep(2)
        
        # Start Streamlit UI (this will block)
        try:
            run_streamlit_ui()
        except KeyboardInterrupt:
            logger.info("Shutting down application...")
            api_task.cancel()
            
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to run full application: {e}")
        raise


def run_health_check():
    """Run a health check on the system."""
    try:
        import requests
        
        logger = logging.getLogger(__name__)
        logger.info("Running system health check...")
        
        # Check API health
        try:
            response = requests.get(f"http://{settings.fastapi_host}:{settings.fastapi_port}/health", timeout=5)
            if response.status_code == 200:
                logger.info("✅ API server is healthy")
            else:
                logger.warning(f"⚠️ API server returned status {response.status_code}")
        except requests.exceptions.ConnectionError:
            logger.warning("⚠️ API server is not running or not accessible")
        except Exception as e:
            logger.error(f"❌ Error checking API health: {e}")
        
        # Check required services
        services_status = []
        
        # Check Groq API key
        if settings.groq_api_key:
            services_status.append("✅ Groq API key configured")
        else:
            services_status.append("❌ Groq API key missing")
        
        # Check directories
        for dir_name, directory in [
            ("Data", settings.data_dir),
            ("Logs", settings.logs_dir),
            ("Exports", settings.exports_dir)
        ]:
            if directory.exists() and directory.is_dir():
                services_status.append(f"✅ {dir_name} directory exists: {directory}")
            else:
                services_status.append(f"❌ {dir_name} directory missing: {directory}")
        
        print("\n=== System Health Check ===")
        for status in services_status:
            print(status)
        print("===========================\n")
        
        return all("✅" in status for status in services_status)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Health check failed: {e}")
        return False


def create_sample_env_file():
    """Create a sample .env file with template values."""
    try:
        env_file = project_root / ".env"
        
        if env_file.exists():
            print(f".env file already exists at {env_file}")
            return False
        
        sample_content = """# Biomedical Landscape Analyzer Configuration
# Copy this file to .env and fill in your actual values

# Required: Groq API Key for LLM inference
GROQ_API_KEY=your_groq_api_key_here

# Optional: NCBI API settings for PubMed access
NCBI_API_KEY=your_ncbi_api_key_here
NCBI_EMAIL=your_email@example.com

# ChromaDB Settings
CHROMADB_HOST=localhost
CHROMADB_PORT=8000
CHROMADB_PERSIST_DIRECTORY=./data/chromadb

# Application Settings
LOG_LEVEL=INFO
MAX_CONCURRENT_REQUESTS=5
PUBMED_REQUEST_DELAY=0.34

# Server Configuration
STREAMLIT_SERVER_PORT=8501
FASTAPI_HOST=0.0.0.0
FASTAPI_PORT=8000
"""
        
        with open(env_file, 'w') as f:
            f.write(sample_content)
        
        print(f"✅ Sample .env file created at {env_file}")
        print("Please edit this file with your actual configuration values.")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Biomedical Landscape Analyzer - Systematic Literature Analysis Tool"
    )
    
    # Add subcommands
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Run command
    run_parser = subparsers.add_parser('run', help='Run the application')
    run_parser.add_argument(
        '--mode', 
        choices=['api', 'ui', 'full'],
        default='full',
        help='Run mode: api (FastAPI only), ui (Streamlit only), or full (both)'
    )
    
    # Health check command
    subparsers.add_parser('health', help='Run system health check')
    
    # Setup command
    subparsers.add_parser('setup', help='Set up the application environment')
    
    # Create env command
    subparsers.add_parser('create-env', help='Create a sample .env file')
    
    # Parse arguments
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'create-env':
            create_sample_env_file()
            return
        
        # Set up environment for all other commands
        if not setup_environment():
            print("❌ Environment setup failed. Cannot continue.")
            sys.exit(1)
        
        if args.command == 'setup':
            print("✅ Environment setup completed successfully!")
            
        elif args.command == 'health':
            if run_health_check():
                print("✅ System health check passed!")
                sys.exit(0)
            else:
                print("❌ System health check failed!")
                sys.exit(1)
                
        elif args.command == 'run':
            if args.mode == 'api':
                print("🚀 Starting API server...")
                asyncio.run(run_api_server())
                
            elif args.mode == 'ui':
                print("🚀 Starting Streamlit UI...")
                run_streamlit_ui()
                
            else:  # full mode
                print("🚀 Starting full application...")
                asyncio.run(run_full_application())
    
    except KeyboardInterrupt:
        print("\n👋 Shutting down gracefully...")
        
    except BiomedicalAnalyzerError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Application error: {e.message}")
        print(f"❌ Application error: {e.message}")
        if e.details:
            print(f"Details: {e.details}")
        sys.exit(1)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()