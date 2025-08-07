"""Base agent class with common functionality."""

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import uuid4

from models.chat_models import MessageRole, AgentType, ChatMessage
from services.groq_service import GroqService
from db.chat_memory import ChatMemory

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all specialized agents."""
    
    def __init__(
        self,
        agent_type: AgentType,
        groq_service: GroqService,
        chat_memory: ChatMemory,
        system_prompt: str
    ):
        self.agent_type = agent_type
        self.groq_service = groq_service
        self.chat_memory = chat_memory
        self.system_prompt = system_prompt
        self.logger = logging.getLogger(f"{__name__}.{agent_type.value}")
    
    async def process_message(
        self,
        message: str,
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Process a user message and return agent response."""
        try:
            # Add user message to chat memory
            await self.chat_memory.add_message(
                session_id=session_id,
                role=MessageRole.USER,
                content=message,
                context=context
            )
            
            # Set this agent as current
            await self.chat_memory.set_current_agent(session_id, self.agent_type)
            
            # Get conversation context
            conversation_context = await self.chat_memory.get_conversation_context(session_id)
            
            # Add system prompt
            full_context = [{"role": "system", "content": self.system_prompt}]
            full_context.extend(conversation_context)
            
            # Generate response using specific agent logic
            response = await self._generate_response(full_context, session_id, context)
            
            # Add agent response to chat memory
            await self.chat_memory.add_message(
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=response,
                agent_type=self.agent_type,
                context=context
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing message: {e}")
            error_msg = f"I encountered an error: {str(e)}"
            
            # Still log the error response
            await self.chat_memory.add_message(
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=error_msg,
                agent_type=self.agent_type
            )
            
            return error_msg
    
    @abstractmethod
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate agent-specific response. Must be implemented by subclasses."""
        pass
    
    async def _get_relevant_memory(
        self,
        session_id: str,
        query: str,
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """Get relevant information from conversation history."""
        return await self.chat_memory.search_conversation_history(
            session_id=session_id,
            query=query,
            n_results=n_results
        )
    
    async def _update_session_context(
        self,
        session_id: str,
        updates: Dict[str, Any]
    ) -> None:
        """Update session context with new information."""
        await self.chat_memory.update_session_context(session_id, updates)
    
    def _build_context_prompt(
        self,
        relevant_memory: List[Dict[str, Any]],
        current_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build context prompt from relevant memory and current context."""
        context_parts = []
        
        if relevant_memory:
            context_parts.append("Relevant conversation history:")
            for i, mem in enumerate(relevant_memory[:3], 1):
                context_parts.append(f"{i}. {mem['content'][:200]}...")
        
        if current_context:
            context_parts.append(f"\nCurrent context: {current_context}")
        
        return "\n".join(context_parts) if context_parts else ""
    
    async def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities."""
        return [
            "Process natural language queries",
            "Maintain conversation context",
            "Access conversation history",
            "Provide domain-specific responses"
        ]
    
    async def get_status(self) -> Dict[str, Any]:
        """Return current agent status."""
        return {
            "agent_type": self.agent_type.value,
            "status": "active",
            "capabilities": await self.get_capabilities(),
            "last_activity": datetime.now().isoformat()
        }