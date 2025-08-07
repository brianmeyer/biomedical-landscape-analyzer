"""Configuration settings for the biomedical landscape analyzer."""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    groq_api_key: str
    ncbi_api_key: Optional[str] = None
    ncbi_email: Optional[str] = None
    
    # ChromaDB Settings
    chromadb_host: str = "localhost"
    chromadb_port: int = 8000
    chromadb_persist_directory: str = "./data/chromadb"
    
    # Application Settings
    log_level: str = "INFO"
    max_concurrent_requests: int = 5
    pubmed_request_delay: float = 0.34
    
    # Server Configuration
    streamlit_server_port: int = 8501
    fastapi_host: str = "0.0.0.0"
    fastapi_port: int = 8000
    
    # Paths
    project_root: Path = Path(__file__).parent.parent
    data_dir: Path = project_root / "data"
    logs_dir: Path = project_root / "logs"
    exports_dir: Path = project_root / "exports"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        self.data_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        self.exports_dir.mkdir(exist_ok=True)


# Global settings instance
settings = Settings()