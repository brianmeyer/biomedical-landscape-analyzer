#!/usr/bin/env python3
"""Start both API and UI servers concurrently."""

import subprocess
import sys
import time
from pathlib import Path

def main():
    """Start both servers."""
    print("🚀 Starting Biomedical Landscape Analyzer...")
    
    # Start API server
    print("Starting FastAPI server...")
    api_process = subprocess.Popen([
        sys.executable, "main.py", "run", "--mode", "api"
    ])
    
    # Wait for API to start
    time.sleep(3)
    
    # Start UI server
    print("Starting Streamlit UI...")
    ui_process = subprocess.Popen([
        sys.executable, "main.py", "run", "--mode", "ui"
    ])
    
    print("✅ Both servers started!")
    print("🌐 API: http://localhost:8000")
    print("🖥️  UI: http://localhost:8501")
    print("\nPress Ctrl+C to stop both servers...")
    
    try:
        # Wait for both processes
        api_process.wait()
        ui_process.wait()
    except KeyboardInterrupt:
        print("\n👋 Shutting down servers...")
        api_process.terminate()
        ui_process.terminate()
        api_process.wait()
        ui_process.wait()
        print("✅ Servers stopped!")

if __name__ == "__main__":
    main()