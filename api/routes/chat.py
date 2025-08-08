"""Chat and conversation endpoints."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from models.chat_models import ChatMessage, MessageRole, AgentType
from db.chat_memory import ChatMemory

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependency to get services
async def get_chat_memory():
    from api.main import chat_memory
    return chat_memory


# Pydantic models for request/response
class SendMessageRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None
    agent_type: Optional[str] = None


class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    agent_type: Optional[str] = None
    timestamp: str
    context: Optional[Dict[str, Any]] = None
    references: Optional[List[str]] = None


class ConversationResponse(BaseModel):
    session_id: str
    messages: List[ChatMessageResponse]
    total_messages: int
    current_agent: Optional[str] = None
    session_context: Optional[Dict[str, Any]] = None


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageResponse)
async def send_message(
    session_id: str,
    request: SendMessageRequest,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Send a message to a chat session."""
    try:
        # Ensure session exists
        session = await chat_memory.load_session(session_id)
        if not session:
            # Create session if it doesn't exist
            session = await chat_memory.create_session(session_id, "api_user")
        
        # Add user message to chat memory
        user_message = await chat_memory.add_message(
            session_id=session_id,
            role=MessageRole.USER,
            content=request.message,
            context=request.context
        )
        
        return ChatMessageResponse(
            id=user_message.id,
            session_id=session_id,
            role=user_message.role.value,
            content=user_message.content,
            timestamp=user_message.timestamp.isoformat(),
            context=user_message.context,
            references=user_message.references
        )
        
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageResponse])
async def get_messages(
    session_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    role: Optional[str] = Query(None, regex="^(user|assistant|system|agent)$"),
    agent_type: Optional[str] = Query(None),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get messages from a chat session with optional filtering."""
    try:
        messages = await chat_memory.get_session_messages(
            session_id=session_id,
            limit=limit + offset  # Get more to handle offset
        )
        
        # Apply role filter if specified
        if role:
            messages = [msg for msg in messages if msg.role.value == role]
        
        # Apply agent type filter if specified
        if agent_type:
            messages = [msg for msg in messages if msg.agent_type and msg.agent_type.value == agent_type]
        
        # Apply pagination after filtering
        messages = messages[offset:offset + limit]
        
        return [
            ChatMessageResponse(
                id=msg.id,
                session_id=session_id,
                role=msg.role.value,
                content=msg.content,
                agent_type=msg.agent_type.value if msg.agent_type else None,
                timestamp=msg.timestamp.isoformat(),
                context=msg.context,
                references=msg.references
            )
            for msg in messages
        ]
        
    except Exception as e:
        logger.error(f"Error getting messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/conversation", response_model=ConversationResponse)
async def get_conversation(
    session_id: str,
    limit: int = Query(50, ge=1, le=200),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get the full conversation context for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        messages = await chat_memory.get_session_messages(
            session_id=session_id,
            limit=limit
        )
        
        return ConversationResponse(
            session_id=session_id,
            messages=[
                ChatMessageResponse(
                    id=msg.id,
                    session_id=session_id,
                    role=msg.role.value,
                    content=msg.content,
                    agent_type=msg.agent_type.value if msg.agent_type else None,
                    timestamp=msg.timestamp.isoformat(),
                    context=msg.context,
                    references=msg.references
                )
                for msg in messages
            ],
            total_messages=session.total_messages,
            current_agent=session.current_agent.value if session.current_agent else None,
            session_context=session.context
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}/messages/{message_id}")
async def delete_message(
    session_id: str,
    message_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Delete a specific message from the conversation."""
    try:
        # Check if session exists
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # In a real implementation, you'd delete the specific message
        # For now, we'll return a success response
        return {
            "session_id": session_id,
            "message_id": message_id,
            "message": "Message deletion requested (not implemented in current chat memory)"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/sessions/{session_id}/context")
async def update_session_context(
    session_id: str,
    context_updates: Dict[str, Any],
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Update the session context."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        await chat_memory.update_session_context(session_id, context_updates)
        
        return {
            "session_id": session_id,
            "message": "Session context updated successfully",
            "updated_keys": list(context_updates.keys())
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/context")
async def get_session_context(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get the current session context."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        return {
            "session_id": session_id,
            "context": session.context or {},
            "current_agent": session.current_agent.value if session.current_agent else None,
            "last_activity": session.last_activity.isoformat(),
            "total_messages": session.total_messages
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/search")
async def search_conversation_history(
    session_id: str,
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Search through conversation history using semantic search."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Perform semantic search
        search_results = await chat_memory.search_conversation_history(
            session_id=session_id,
            query=query,
            n_results=limit
        )
        
        return {
            "session_id": session_id,
            "query": query,
            "results": search_results,
            "total_results": len(search_results)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching conversation history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/clear")
async def clear_conversation(
    session_id: str,
    keep_context: bool = Query(True, description="Whether to keep session context"),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Clear conversation history for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # In a real implementation, you'd clear the messages but potentially keep context
        # For now, we'll return a success response
        return {
            "session_id": session_id,
            "message": "Conversation clearing requested (not fully implemented)",
            "keep_context": keep_context
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/summary")
async def get_conversation_summary(
    session_id: str,
    limit: int = Query(100, ge=10, le=500),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get a summary of the conversation."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        messages = await chat_memory.get_session_messages(
            session_id=session_id,
            limit=limit
        )
        
        # Create summary statistics
        user_messages = len([msg for msg in messages if msg.role == MessageRole.USER])
        assistant_messages = len([msg for msg in messages if msg.role == MessageRole.ASSISTANT])
        
        # Agent activity
        agent_activity = {}
        for msg in messages:
            if msg.agent_type:
                agent = msg.agent_type.value
                agent_activity[agent] = agent_activity.get(agent, 0) + 1
        
        # Recent activity (last 24 hours)
        now = datetime.now()
        recent_messages = [
            msg for msg in messages 
            if (now - msg.timestamp).total_seconds() < 86400  # 24 hours
        ]
        
        return {
            "session_id": session_id,
            "summary": {
                "total_messages": len(messages),
                "user_messages": user_messages,
                "assistant_messages": assistant_messages,
                "agent_activity": agent_activity,
                "recent_activity": {
                    "messages_last_24h": len(recent_messages),
                    "last_message_time": messages[0].timestamp.isoformat() if messages else None
                },
                "session_duration": {
                    "created_at": session.created_at.isoformat(),
                    "last_activity": session.last_activity.isoformat()
                },
                "current_agent": session.current_agent.value if session.current_agent else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/feedback")
async def submit_message_feedback(
    session_id: str,
    message_id: str,
    helpful: bool,
    feedback: Optional[str] = None,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Submit feedback for a specific message."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # In a real implementation, you'd update the specific message with feedback
        # For now, we'll store it in session context
        feedback_key = f"message_feedback_{message_id}"
        feedback_data = {
            "helpful": helpful,
            "feedback": feedback,
            "timestamp": datetime.now().isoformat()
        }
        
        await chat_memory.update_session_context(session_id, {
            feedback_key: feedback_data
        })
        
        return {
            "session_id": session_id,
            "message_id": message_id,
            "message": "Feedback submitted successfully",
            "feedback": feedback_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))