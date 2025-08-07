"""Centralized logging configuration and utilities."""

import logging
import logging.handlers
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from config.settings import settings


class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output."""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record):
        # Add color to levelname
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)


class StructuredFormatter(logging.Formatter):
    """Structured JSON formatter for file logging."""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'session_id'):
            log_entry['session_id'] = record.session_id
        
        if hasattr(record, 'agent_type'):
            log_entry['agent_type'] = record.agent_type
        
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        
        return str(log_entry)


def setup_logging(
    log_level: Optional[str] = None,
    log_to_file: bool = True,
    log_to_console: bool = True,
    structured_logging: bool = False
) -> None:
    """Set up centralized logging configuration."""
    
    # Determine log level
    if log_level is None:
        log_level = settings.log_level
    
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create logs directory if it doesn't exist
    settings.logs_dir.mkdir(exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        
        if structured_logging:
            console_formatter = StructuredFormatter()
        else:
            console_formatter = ColoredFormatter(
                '%(asctime)s - %(name)-20s - %(levelname)-8s - %(message)s'
            )
        
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    
    # File handler
    if log_to_file:
        # Main log file with rotation
        log_file = settings.logs_dir / "app.log"
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        
        if structured_logging:
            file_formatter = StructuredFormatter()
        else:
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
        
        # Error log file (only errors and above)
        error_log_file = settings.logs_dir / "errors.log"
        
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        
        error_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s\n'
            'Function: %(funcName)s - Line: %(lineno)d\n'
            'Path: %(pathname)s\n'
            '%(message)s\n'
        )
        
        error_handler.setFormatter(error_formatter)
        root_logger.addHandler(error_handler)
    
    # Set specific loggers to appropriate levels
    _configure_third_party_loggers()
    
    logging.info("Logging system initialized")


def _configure_third_party_loggers():
    """Configure third-party library loggers to reduce noise."""
    # Reduce noise from common third-party libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('chromadb').setLevel(logging.WARNING)
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('groq').setLevel(logging.WARNING)
    
    # Set Streamlit to WARNING to reduce noise
    logging.getLogger('streamlit').setLevel(logging.WARNING)
    
    # Set FastAPI/Uvicorn loggers
    logging.getLogger('uvicorn.access').setLevel(logging.INFO)
    logging.getLogger('uvicorn.error').setLevel(logging.INFO)
    logging.getLogger('fastapi').setLevel(logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name."""
    return logging.getLogger(name)


class SessionContextFilter(logging.Filter):
    """Logging filter to add session context to log records."""
    
    def __init__(self, session_id: str, agent_type: Optional[str] = None):
        super().__init__()
        self.session_id = session_id
        self.agent_type = agent_type
    
    def filter(self, record):
        record.session_id = self.session_id
        if self.agent_type:
            record.agent_type = self.agent_type
        return True


class AgentLogger:
    """Logger wrapper for agents with automatic context addition."""
    
    def __init__(self, logger_name: str, session_id: str, agent_type: str):
        self.logger = logging.getLogger(logger_name)
        self.session_id = session_id
        self.agent_type = agent_type
        
        # Add context filter
        context_filter = SessionContextFilter(session_id, agent_type)
        self.logger.addFilter(context_filter)
    
    def debug(self, msg: str, **kwargs):
        """Log debug message with context."""
        self.logger.debug(msg, extra={'session_id': self.session_id, 'agent_type': self.agent_type}, **kwargs)
    
    def info(self, msg: str, **kwargs):
        """Log info message with context."""
        self.logger.info(msg, extra={'session_id': self.session_id, 'agent_type': self.agent_type}, **kwargs)
    
    def warning(self, msg: str, **kwargs):
        """Log warning message with context."""
        self.logger.warning(msg, extra={'session_id': self.session_id, 'agent_type': self.agent_type}, **kwargs)
    
    def error(self, msg: str, **kwargs):
        """Log error message with context."""
        self.logger.error(msg, extra={'session_id': self.session_id, 'agent_type': self.agent_type}, **kwargs)
    
    def critical(self, msg: str, **kwargs):
        """Log critical message with context."""
        self.logger.critical(msg, extra={'session_id': self.session_id, 'agent_type': self.agent_type}, **kwargs)


def log_function_call(func):
    """Decorator to log function calls with parameters and execution time."""
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        
        # Log function entry
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        
        start_time = datetime.now()
        
        try:
            result = func(*args, **kwargs)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            logger.debug(f"{func.__name__} completed in {execution_time:.3f}s")
            return result
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"{func.__name__} failed after {execution_time:.3f}s: {e}")
            raise
    
    return wrapper


async def log_async_function_call(func):
    """Decorator to log async function calls with parameters and execution time."""
    async def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        
        # Log function entry
        logger.debug(f"Calling async {func.__name__} with args={args}, kwargs={kwargs}")
        
        start_time = datetime.now()
        
        try:
            result = await func(*args, **kwargs)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            logger.debug(f"Async {func.__name__} completed in {execution_time:.3f}s")
            return result
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"Async {func.__name__} failed after {execution_time:.3f}s: {e}")
            raise
    
    return wrapper


class LoggingMixin:
    """Mixin class to add logging capabilities to any class."""
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class."""
        return logging.getLogger(f"{self.__class__.__module__}.{self.__class__.__name__}")
    
    def log_debug(self, msg: str, **kwargs):
        """Log debug message."""
        self.logger.debug(msg, **kwargs)
    
    def log_info(self, msg: str, **kwargs):
        """Log info message."""
        self.logger.info(msg, **kwargs)
    
    def log_warning(self, msg: str, **kwargs):
        """Log warning message."""
        self.logger.warning(msg, **kwargs)
    
    def log_error(self, msg: str, **kwargs):
        """Log error message."""
        self.logger.error(msg, **kwargs)
    
    def log_critical(self, msg: str, **kwargs):
        """Log critical message."""
        self.logger.critical(msg, **kwargs)


def create_audit_logger() -> logging.Logger:
    """Create a special audit logger for tracking important system events."""
    audit_logger = logging.getLogger('audit')
    audit_logger.setLevel(logging.INFO)
    
    # Audit log file
    audit_log_file = settings.logs_dir / "audit.log"
    
    audit_handler = logging.handlers.RotatingFileHandler(
        audit_log_file,
        maxBytes=50 * 1024 * 1024,  # 50MB
        backupCount=10,
        encoding='utf-8'
    )
    
    audit_formatter = logging.Formatter(
        '%(asctime)s - AUDIT - %(message)s'
    )
    
    audit_handler.setFormatter(audit_formatter)
    audit_logger.addHandler(audit_handler)
    
    # Prevent propagation to root logger
    audit_logger.propagate = False
    
    return audit_logger


def audit_log(event: str, details: dict = None, session_id: str = None, user_id: str = None):
    """Log an audit event."""
    audit_logger = logging.getLogger('audit')
    
    audit_entry = {
        'event': event,
        'timestamp': datetime.utcnow().isoformat(),
        'session_id': session_id,
        'user_id': user_id,
        'details': details or {}
    }
    
    audit_logger.info(str(audit_entry))


# Initialize logging when module is imported
try:
    setup_logging()
except Exception as e:
    print(f"Warning: Failed to initialize logging: {e}")
    # Fallback to basic logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )