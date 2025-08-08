"""FastAPI backend for biomedical landscape analyzer."""

import logging
import asyncio
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
import json
from datetime import datetime

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn

from config.settings import settings
from services.groq_service import GroqService
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from agents.orchestrator import OrchestratorAgent

# Import route modules
from .routes import research, chat, search, analysis

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected for session {session_id}")
    
    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected for session {session_id}")
    
    async def send_personal_message(self, message: dict, session_id: str):
        if session_id in self.active_connections:
            try:
                await self.active_connections[session_id].send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending WebSocket message: {e}")
                self.disconnect(session_id)
    
    async def broadcast_progress(self, message: dict, session_id: str):
        """Send progress updates to connected clients."""
        await self.send_personal_message({
            "type": "progress",
            "data": message,
            "timestamp": datetime.now().isoformat()
        }, session_id)


# Global instances
groq_service = GroqService()
vector_memory = VectorMemory()
chat_memory = ChatMemory(vector_memory)
orchestrator = None
connection_manager = ConnectionManager()
security = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    # Startup
    logger.info("Starting biomedical landscape analyzer API...")
    
    # Initialize orchestrator with all agents
    global orchestrator
    orchestrator = OrchestratorAgent(groq_service, chat_memory, vector_memory)
    
    logger.info("API startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down API...")
    # Cleanup code here if needed
    logger.info("API shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Biomedical Landscape Analyzer API",
    description="API for systematic biomedical literature analysis and research landscape mapping",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],  # Streamlit default ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Authentication dependency (optional - can be enhanced)
async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """Optional authentication - currently returns anonymous user."""
    if credentials:
        # In a real implementation, validate the token
        return {"user_id": "authenticated_user", "permissions": ["read", "write"]}
    else:
        return {"user_id": "anonymous", "permissions": ["read", "write"]}


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


# WebSocket endpoint for real-time updates
@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time progress updates."""
    await connection_manager.connect(websocket, session_id)
    try:
        while True:
            # Keep connection alive and listen for messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "ping":
                await connection_manager.send_personal_message({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                }, session_id)
            
    except WebSocketDisconnect:
        connection_manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
        connection_manager.disconnect(session_id)


# Main chat endpoint for orchestrator
@app.post("/chat/{session_id}")
async def chat_with_orchestrator(
    session_id: str,
    message: Dict[str, Any],
    user: Dict[str, str] = Depends(get_current_user)
):
    """Main chat endpoint that routes through the orchestrator."""
    try:
        user_message = message.get("message", "")
        if not user_message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Send progress update
        await connection_manager.broadcast_progress({
            "status": "processing",
            "message": "Processing your request..."
        }, session_id)
        
        # Process message through orchestrator
        response = await orchestrator.process_message(
            message=user_message,
            session_id=session_id,
            context=message.get("context")
        )
        
        # Send completion update
        await connection_manager.broadcast_progress({
            "status": "complete",
            "message": "Request processed successfully"
        }, session_id)
        
        return {
            "session_id": session_id,
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "agent": "orchestrator"
        }
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        
        # Send error update
        await connection_manager.broadcast_progress({
            "status": "error",
            "message": f"Error processing request: {str(e)}"
        }, session_id)
        
        raise HTTPException(status_code=500, detail=str(e))


# Session management endpoints
@app.post("/sessions")
async def create_session(
    session_data: Dict[str, Any],
    user: Dict[str, str] = Depends(get_current_user)
):
    """Create a new research session."""
    try:
        session_id = session_data.get("session_id")
        if not session_id:
            import uuid
            session_id = str(uuid.uuid4())
        
        title = session_data.get("title", f"Research Session {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        description = session_data.get("description", "")
        
        # Initialize session through chat memory
        session = await chat_memory.create_chat_session(
            research_session_id=session_id,
            title=title
        )
        
        # Set initial context
        context_updates = {
            "title": title,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "workflow_stage": "initialization"
        }
        
        if session_data.get("research_question"):
            context_updates["research_requirements"] = {
                "research_question": session_data["research_question"]
            }
            
        await chat_memory.update_session_context(session_id, context_updates)
        
        return {
            "session_id": session_id,
            "title": title,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
        
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    user: Dict[str, str] = Depends(get_current_user)
):
    """Get session details and status."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get workflow status
        workflow_status = await orchestrator.get_workflow_status(session_id)
        
        # Get papers count
        papers = await vector_memory.get_session_papers(session_id)
        
        return {
            "session_id": session_id,
            "created_at": session.created_at.isoformat(),
            "last_activity": session.last_activity.isoformat(),
            "total_messages": session.total_messages,
            "workflow_status": workflow_status,
            "papers_count": len(papers),
            "context": session.context or {}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: str,
    limit: int = 50,
    offset: int = 0,
    user: Dict[str, str] = Depends(get_current_user)
):
    """Get chat messages for a session."""
    try:
        messages = await chat_memory.get_session_messages(
            session_id=session_id,
            limit=limit,
            offset=offset
        )
        
        return {
            "session_id": session_id,
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role.value,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "agent_type": msg.agent_type.value if msg.agent_type else None
                }
                for msg in messages
            ],
            "limit": limit,
            "offset": offset,
            "total": len(messages)
        }
        
    except Exception as e:
        logger.error(f"Error getting session messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    user: Dict[str, str] = Depends(get_current_user)
):
    """Delete a research session."""
    try:
        # Delete session data
        await chat_memory.delete_session(session_id)
        
        # Clean up vector memory
        await vector_memory.delete_session_data(session_id)
        
        return {"message": "Session deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Agent-specific endpoints
@app.get("/agents/{agent_type}/capabilities")
async def get_agent_capabilities(
    agent_type: str,
    user: Dict[str, str] = Depends(get_current_user)
):
    """Get capabilities of a specific agent."""
    try:
        agent_mapping = {
            "orchestrator": orchestrator,
            "requirements": orchestrator.agents.get("requirements_gathering"),
            "pubmed": orchestrator.agents.get("pubmed_search"),
            "landscape": orchestrator.agents.get("landscape_analysis"),
            "data_processing": orchestrator.agents.get("data_processing")
        }
        
        agent = agent_mapping.get(agent_type)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        capabilities = await agent.get_capabilities()
        
        return {
            "agent_type": agent_type,
            "capabilities": capabilities
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting agent capabilities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# System status endpoint
@app.get("/status")
async def system_status(user: Dict[str, str] = Depends(get_current_user)):
    """Get overall system status."""
    try:
        # Test all services
        vector_status = await vector_memory.health_check()
        
        # Count active sessions (if implemented in chat_memory)
        active_sessions = len(connection_manager.active_connections)
        
        return {
            "system_status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "groq_service": "healthy",
                "vector_memory": vector_status,
                "chat_memory": "healthy",
                "orchestrator": "healthy" if orchestrator else "initializing"
            },
            "active_websocket_connections": active_sessions,
            "version": "1.0.0"
        }
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return {
            "system_status": "degraded",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


# Include route modules
app.include_router(research.router, prefix="/api/research", tags=["research"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Run the server
    uvicorn.run(
        "api.main:app",
        host=settings.fastapi_host,
        port=settings.fastapi_port,
        reload=True,
        log_level=settings.log_level.lower()
    )