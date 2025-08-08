"""Chat memory management for conversation context."""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from uuid import uuid4

from models.chat_models import ChatMessage, ChatSession, MessageRole, AgentType
from .vector_memory import VectorMemory

logger = logging.getLogger(__name__)


class ChatMemory:
    """Memory manager for chat conversations with context retention."""
    
    def __init__(self, vector_memory: VectorMemory):
        self.vector_memory = vector_memory
        self.active_sessions: Dict[str, ChatSession] = {}
        self.context_window_size = 20  # Messages to keep in working memory
        self.max_context_age = timedelta(hours=24)  # Context expiry time
    
    async def create_chat_session(
        self,
        research_session_id: str,
        title: str
    ) -> ChatSession:
        """Create a new chat session."""
        session = ChatSession(
            id=str(uuid4()),
            research_session_id=research_session_id,
            title=title
        )
        
        self.active_sessions[session.id] = session
        return session
    
    async def add_message(
        self,
        session_id: str,
        role: MessageRole,
        content: str,
        agent_type: Optional[AgentType] = None,
        context: Optional[Dict[str, Any]] = None,
        references: Optional[List[str]] = None
    ) -> ChatMessage:
        """Add a message to a chat session."""
        message = ChatMessage(
            id=str(uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            agent_type=agent_type,
            context=context,
            references=references or []
        )
        
        # Add to active session if loaded
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session.messages.append(message)
            session.total_messages += 1
            session.last_activity = datetime.now()
            session.updated_at = datetime.now()
            
            # Update token count if available
            if message.token_count:
                session.total_tokens += message.token_count
        
        # Store in vector database for persistence and search
        await self.vector_memory.store_chat_messages([message], session_id)
        
        return message
    
    async def get_session_messages(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[ChatMessage]:
        """Get messages from a chat session."""
        # Try to get from active session first
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            messages = session.messages
            if limit:
                messages = messages[-limit:]  # Get most recent messages
            return messages
        
        # Otherwise search in vector database
        return await self._load_session_from_db(session_id, limit)
    
    async def get_conversation_context(
        self,
        session_id: str,
        include_system: bool = True
    ) -> List[Dict[str, str]]:
        """Get conversation context for LLM API calls."""
        messages = await self.get_session_messages(session_id, self.context_window_size)
        
        context = []
        for message in messages:
            # Skip system messages if not requested
            if not include_system and message.role == MessageRole.SYSTEM:
                continue
            
            # Convert to LLM API format
            context.append({
                "role": message.role.value,
                "content": message.content
            })
        
        return context
    
    async def search_conversation_history(
        self,
        session_id: str,
        query: str,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Search conversation history semantically."""
        return await self.vector_memory.search_chat_history(
            query=query,
            session_id=session_id,
            n_results=n_results
        )
    
    async def get_relevant_context(
        self,
        session_id: str,
        current_query: str,
        n_results: int = 3
    ) -> List[ChatMessage]:
        """Get contextually relevant messages from history."""
        # Search for relevant messages
        relevant_msgs = await self.search_conversation_history(
            session_id=session_id,
            query=current_query,
            n_results=n_results
        )
        
        # Convert back to ChatMessage objects
        messages = []
        for msg_data in relevant_msgs:
            message = ChatMessage(
                id=str(uuid4()),  # Generate new ID for context message
                session_id=session_id,
                role=MessageRole(msg_data["role"]),
                content=msg_data["content"],
                agent_type=AgentType(msg_data["agent_type"]) if msg_data["agent_type"] else None,
                timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                context=msg_data["context"],
                references=msg_data["references"]
            )
            messages.append(message)
        
        return messages
    
    async def update_session_context(
        self,
        session_id: str,
        context_updates: Dict[str, Any]
    ) -> None:
        """Update session-level context information."""
        # First try direct chat session ID lookup
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session.context.update(context_updates)
            session.updated_at = datetime.now()
            return
            
        # Then try research session ID lookup
        for chat_session_id, session in self.active_sessions.items():
            if session.research_session_id == session_id:
                session.context.update(context_updates)
                session.updated_at = datetime.now()
                return
    
    async def set_current_agent(
        self,
        session_id: str,
        agent_type: AgentType
    ) -> None:
        """Set the currently active agent for the session."""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session.current_agent = agent_type
            session.updated_at = datetime.now()
    
    async def load_session(self, session_id: str) -> Optional[ChatSession]:
        """Load a chat session into active memory."""
        if session_id in self.active_sessions:
            return self.active_sessions[session_id]
        
        # Check if this is a research session ID (look for sessions by research_session_id)
        for chat_session_id, session in self.active_sessions.items():
            if session.research_session_id == session_id:
                return session
        
        # Try to reconstruct from vector database
        messages = await self._load_session_from_db(session_id)
        
        if messages:
            # Create session object
            session = ChatSession(
                id=session_id,
                research_session_id=messages[0].session_id,  # Assuming all messages have same research session
                title=f"Restored Session {session_id[:8]}",
                messages=messages,
                total_messages=len(messages),
                total_tokens=sum(msg.token_count or 0 for msg in messages)
            )
            
            self.active_sessions[session_id] = session
            return session
        
        return None
    
    async def _load_session_from_db(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[ChatMessage]:
        """Load chat messages from vector database."""
        # Search for all messages in this session
        # Note: This is a simplified approach; in production you might want
        # to store session data separately from individual messages
        try:
            results = await self.vector_memory.search_chat_history(
                query="",  # Empty query to get all
                session_id=session_id,
                n_results=limit or 1000
            )
            
            messages = []
            for msg_data in results:
                message = ChatMessage(
                    id=str(uuid4()),
                    session_id=session_id,
                    role=MessageRole(msg_data["role"]),
                    content=msg_data["content"],
                    agent_type=AgentType(msg_data["agent_type"]) if msg_data["agent_type"] else None,
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                    context=msg_data["context"],
                    references=msg_data["references"]
                )
                messages.append(message)
            
            # Sort by timestamp
            messages.sort(key=lambda m: m.timestamp)
            
            if limit:
                messages = messages[-limit:]
            
            return messages
            
        except Exception as e:
            logger.error(f"Failed to load session from DB: {e}")
            return []
    
    async def cleanup_old_sessions(self) -> None:
        """Remove inactive sessions from memory."""
        current_time = datetime.now()
        inactive_sessions = []
        
        for session_id, session in self.active_sessions.items():
            if current_time - session.last_activity > self.max_context_age:
                inactive_sessions.append(session_id)
        
        for session_id in inactive_sessions:
            del self.active_sessions[session_id]
            logger.info(f"Cleaned up inactive session: {session_id}")
    
    async def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get a summary of a chat session."""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            return {
                "session_id": session.id,
                "research_session_id": session.research_session_id,
                "title": session.title,
                "total_messages": session.total_messages,
                "total_tokens": session.total_tokens,
                "created_at": session.created_at.isoformat(),
                "last_activity": session.last_activity.isoformat(),
                "current_agent": session.current_agent.value if session.current_agent else None,
                "context_keys": list(session.context.keys()) if session.context else []
            }
        
        # Try to get basic info from vector DB
        messages = await self._load_session_from_db(session_id, limit=1)
        if messages:
            return {
                "session_id": session_id,
                "research_session_id": messages[0].session_id,
                "title": f"Session {session_id[:8]}",
                "total_messages": len(messages),
                "created_at": messages[0].timestamp.isoformat(),
                "last_activity": messages[-1].timestamp.isoformat() if messages else None,
                "current_agent": None,
                "context_keys": []
            }
        
        return {}