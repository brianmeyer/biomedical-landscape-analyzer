#!/usr/bin/env python3
"""Installation script for biomedical landscape analyzer."""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a command with error handling."""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main installation process."""
    print("🚀 Installing Biomedical Landscape Analyzer")
    print("=" * 50)
    
    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Install setuptools first for Python 3.12
    print("🔧 Installing setuptools for Python 3.12 compatibility...")
    if not run_command("pip install --upgrade pip setuptools wheel", "Upgrading pip and setuptools"):
        print("⚠️  Warning: Could not upgrade pip/setuptools, continuing anyway...")
    
    # Install core dependencies first
    core_deps = [
        "pydantic==2.5.2",
        "pydantic-settings==2.1.0", 
        "python-dotenv==1.0.0",
        "requests==2.31.0",
        "httpx==0.25.2",
    ]
    
    print("🔧 Installing core dependencies...")
    for dep in core_deps:
        if not run_command(f"pip install {dep}", f"Installing {dep}"):
            print(f"❌ Failed to install {dep}")
            continue
    
    # Install remaining dependencies
    print("🔧 Installing remaining dependencies...")
    if not run_command("pip install -r requirements.txt", "Installing from requirements.txt"):
        print("⚠️  Some packages failed to install. Trying alternative approach...")
        
        # Try installing packages individually
        essential_packages = [
            "fastapi==0.104.1",
            "streamlit",
            "uvicorn[standard]",
            "groq",
            "numpy",
            "pandas",
            "matplotlib",
            "plotly",
            "scikit-learn",
            "sentence-transformers",
            "chromadb",
            "biopython",
        ]
        
        for package in essential_packages:
            run_command(f"pip install {package}", f"Installing {package}")
    
    # Create directories
    print("🔧 Creating data directories...")
    directories = ["data", "data/chromadb", "logs", "exports"]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Check if .env exists
    if not os.path.exists(".env"):
        print("⚠️  .env file not found. Please copy .env.template to .env and add your API keys")
        print("   cp .env.template .env")
        print("   # Then edit .env with your GROQ_API_KEY")
    
    print("\n🎉 Installation completed!")
    print("\nNext steps:")
    print("1. Copy .env.template to .env: cp .env.template .env") 
    print("2. Edit .env and add your GROQ_API_KEY")
    print("3. Run the system: python main.py run")
    print("\n🔗 Get your Groq API key at: https://groq.com")

if __name__ == "__main__":
    main()