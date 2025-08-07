"""Chat and conversation models."""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Chat message roles."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AGENT = "agent"


class AgentType(str, Enum):
    """Types of specialized agents."""
    REQUIREMENTS_GATHERING = "requirements_gathering"
    PUBMED_SEARCH = "pubmed_search"
    LANDSCAPE_ANALYSIS = "landscape_analysis"
    DATA_PROCESSING = "data_processing"
    ORCHESTRATOR = "orchestrator"


class ChatMessage(BaseModel):
    """Individual chat message."""
    id: str
    session_id: str
    role: MessageRole
    content: str
    agent_type: Optional[AgentType] = None
    
    # Message metadata
    timestamp: datetime = Field(default_factory=datetime.now)
    token_count: Optional[int] = None
    
    # Context and references
    context: Optional[Dict[str, Any]] = None
    references: Optional[List[str]] = Field(default_factory=list)  # PMIDs, query IDs, etc.
    
    # Vector embedding for semantic search
    embedding: Optional[List[float]] = None
    
    # User feedback
    helpful: Optional[bool] = None
    feedback: Optional[str] = None


class ChatSession(BaseModel):
    """Chat session associated with a research session."""
    id: str
    research_session_id: str
    title: str
    messages: List[ChatMessage] = Field(default_factory=list)
    
    # Session metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)
    
    # Session state
    current_agent: Optional[AgentType] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    
    # Analytics
    total_messages: int = 0
    total_tokens: int = 0
    avg_response_time: Optional[float] = None