"""Research session management routes."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from models.research_models import ResearchSession, ResearchQuestion, SearchCriteria
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from services.requirements_refinement_service import RequirementsRefinementService
from services.groq_service import GroqService

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependency to get services (these would be injected in a real app)
async def get_chat_memory():
    from api.main import chat_memory
    return chat_memory

async def get_vector_memory():
    from api.main import vector_memory
    return vector_memory

async def get_groq_service():
    from api.main import groq_service
    return groq_service

async def get_refinement_service():
    groq_service = await get_groq_service()
    return RequirementsRefinementService(groq_service)


# Pydantic models for request/response
class CreateResearchSessionRequest(BaseModel):
    title: str
    description: Optional[str] = None
    research_question: Optional[str] = None
    pico_elements: Optional[Dict[str, str]] = None


class UpdateResearchSessionRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    research_question: Optional[str] = None
    pico_elements: Optional[Dict[str, str]] = None


class ResearchSessionResponse(BaseModel):
    session_id: str
    title: str
    description: Optional[str] = None
    created_at: str
    updated_at: str
    status: str
    total_papers: int
    papers_included: int
    papers_excluded: int
    workflow_stage: Optional[str] = None
    research_questions: List[Dict[str, Any]] = []


class RequirementsRefinementRequest(BaseModel):
    action: str  # "start" or "continue"
    title: Optional[str] = None
    description: Optional[str] = None
    research_question: Optional[str] = None
    additional_context: Optional[str] = None
    stage: Optional[str] = None
    user_response: Optional[str] = None
    current_requirements: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Dict[str, str]]] = None


class FinalizeRequirementsRequest(BaseModel):
    conversation_history: List[Dict[str, str]]
    action: str = "extract_and_proceed"


@router.post("/sessions", response_model=Dict[str, Any])
async def create_research_session(
    request: CreateResearchSessionRequest,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Create a new research session."""
    try:
        session_id = str(uuid.uuid4())
        
        # Create chat session  
        chat_session = await chat_memory.create_chat_session(
            research_session_id=session_id, 
            title=request.title
        )
        
        # Initialize research context
        research_context = {
            "title": request.title,
            "description": request.description,
            "workflow_stage": "initialization",
            "created_via": "api",
            "created_at": datetime.now().isoformat()
        }
        
        if request.research_question:
            research_context["research_requirements"] = {
                "research_question": request.research_question,
                "pico_elements": request.pico_elements or {}
            }
        
        await chat_memory.update_session_context(session_id, research_context)
        
        return {
            "session_id": session_id,
            "title": request.title,
            "description": request.description,
            "created_at": datetime.now().isoformat(),
            "status": "active",
            "workflow_stage": "initialization"
        }
        
    except Exception as e:
        logger.error(f"Error creating research session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions", response_model=List[Dict[str, Any]])
async def list_research_sessions(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """List research sessions with pagination."""
    try:
        # In a real implementation, this would query a database
        # For now, we'll return a placeholder since ChatMemory doesn't have list functionality
        return []
        
    except Exception as e:
        logger.error(f"Error listing research sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", response_model=ResearchSessionResponse)
async def get_research_session(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Get detailed information about a research session."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        # Get papers associated with session
        papers = await vector_memory.get_session_papers(session_id)
        
        # Extract research session data from context
        context = session.context or {}
        
        response_data = {
            "session_id": session_id,
            "title": context.get("title", "Untitled Research Session"),
            "description": context.get("description"),
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "status": "active",  # Could be derived from context
            "total_papers": len(papers),
            "papers_included": len([p for p in papers if p.inclusion_decision == True]),
            "papers_excluded": len([p for p in papers if p.inclusion_decision == False]),
            "workflow_stage": context.get("workflow_stage"),
            "research_questions": []
        }
        
        # Extract research questions
        if context.get("research_requirements"):
            req = context["research_requirements"]
            response_data["research_questions"] = [{
                "id": "primary",
                "question": req.get("research_question", ""),
                "pico_elements": req.get("pico_elements", {}),
                "created_at": session.created_at.isoformat()
            }]
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting research session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/sessions/{session_id}", response_model=Dict[str, Any])
async def update_research_session(
    session_id: str,
    request: UpdateResearchSessionRequest,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Update research session metadata."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        # Update context with new data
        updates = {}
        
        if request.title is not None:
            updates["title"] = request.title
        
        if request.description is not None:
            updates["description"] = request.description
        
        if request.research_question is not None:
            current_req = session.context.get("research_requirements", {})
            current_req["research_question"] = request.research_question
            
            if request.pico_elements is not None:
                current_req["pico_elements"] = request.pico_elements
            
            updates["research_requirements"] = current_req
        
        if updates:
            updates["updated_at"] = datetime.now().isoformat()
            await chat_memory.update_session_context(session_id, updates)
        
        return {
            "session_id": session_id,
            "message": "Research session updated successfully",
            "updated_fields": list(updates.keys())
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating research session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_research_session(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Delete a research session and all associated data."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        # Delete session data
        await chat_memory.delete_session(session_id)
        
        # Clean up vector memory
        await vector_memory.delete_session_data(session_id)
        
        return {
            "session_id": session_id,
            "message": "Research session deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting research session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/papers")
async def get_session_papers(
    session_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    include_abstracts: bool = Query(False),
    inclusion_status: Optional[str] = Query(None, regex="^(included|excluded|pending)$"),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Get papers associated with a research session."""
    try:
        papers = await vector_memory.get_session_papers(session_id)
        
        # Filter by inclusion status if specified
        if inclusion_status:
            if inclusion_status == "included":
                papers = [p for p in papers if p.inclusion_decision == True]
            elif inclusion_status == "excluded":
                papers = [p for p in papers if p.inclusion_decision == False]
            elif inclusion_status == "pending":
                papers = [p for p in papers if p.inclusion_decision is None]
        
        # Apply pagination
        total_papers = len(papers)
        papers = papers[offset:offset + limit]
        
        # Format response
        paper_data = []
        for paper in papers:
            paper_dict = {
                "pmid": paper.pmid,
                "title": paper.title,
                "authors": paper.authors,
                "journal": paper.journal,
                "publication_date": paper.publication_date,
                "doi": paper.doi,
                "keywords": paper.keywords,
                "mesh_terms": paper.mesh_terms,
                "study_type": paper.study_type,
                "relevance_score": paper.relevance_score,
                "inclusion_decision": paper.inclusion_decision,
                "exclusion_reason": paper.exclusion_reason
            }
            
            if include_abstracts:
                paper_dict["abstract"] = paper.abstract
            
            paper_data.append(paper_dict)
        
        return {
            "session_id": session_id,
            "papers": paper_data,
            "pagination": {
                "limit": limit,
                "offset": offset,
                "total": total_papers,
                "returned": len(paper_data)
            },
            "filters": {
                "inclusion_status": inclusion_status
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting session papers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/analytics")
async def get_session_analytics(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Get analytics and statistics for a research session."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        papers = await vector_memory.get_session_papers(session_id)
        context = session.context or {}
        
        # Basic statistics
        total_papers = len(papers)
        included_papers = len([p for p in papers if p.inclusion_decision == True])
        excluded_papers = len([p for p in papers if p.inclusion_decision == False])
        pending_papers = total_papers - included_papers - excluded_papers
        
        # Journal distribution
        journal_counts = {}
        for paper in papers:
            journal = paper.journal or "Unknown"
            journal_counts[journal] = journal_counts.get(journal, 0) + 1
        
        # Year distribution
        year_counts = {}
        for paper in papers:
            if paper.publication_date:
                try:
                    year = paper.publication_date.split()[-1]
                    year_counts[year] = year_counts.get(year, 0) + 1
                except (IndexError, ValueError):
                    continue
        
        # Study type distribution
        study_type_counts = {}
        for paper in papers:
            study_type = paper.study_type or "Unknown"
            study_type_counts[study_type] = study_type_counts.get(study_type, 0) + 1
        
        # Analysis status
        analysis_status = {
            "clustering_complete": bool(context.get("clusters")),
            "landscape_analysis_complete": bool(context.get("landscape_analysis")),
            "data_extraction_complete": bool(context.get("data_extractions")),
            "statistical_analysis_complete": bool(context.get("statistical_analysis")),
            "meta_analysis_complete": bool(context.get("meta_analysis")),
            "synthesis_complete": bool(context.get("synthesis_complete"))
        }
        
        return {
            "session_id": session_id,
            "paper_statistics": {
                "total": total_papers,
                "included": included_papers,
                "excluded": excluded_papers,
                "pending": pending_papers,
                "inclusion_rate": included_papers / total_papers if total_papers > 0 else 0
            },
            "distributions": {
                "journals": dict(list(journal_counts.items())[:10]),  # Top 10 journals
                "years": year_counts,
                "study_types": study_type_counts
            },
            "analysis_status": analysis_status,
            "workflow_stage": context.get("workflow_stage", "initialization"),
            "session_metadata": {
                "created_at": session.created_at.isoformat(),
                "last_activity": session.last_activity.isoformat(),
                "total_messages": session.total_messages
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/export")
async def export_session_data(
    session_id: str,
    format: str = Query("json", regex="^(json|csv|pdf)$"),
    include_papers: bool = Query(True),
    include_analysis: bool = Query(True),
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Export research session data in various formats."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        export_data = {
            "session_id": session_id,
            "title": session.context.get("title", "Untitled Research Session"),
            "description": session.context.get("description"),
            "created_at": session.created_at.isoformat(),
            "exported_at": datetime.now().isoformat(),
            "format": format
        }
        
        if include_papers:
            papers = await vector_memory.get_session_papers(session_id)
            export_data["papers"] = [paper.dict() for paper in papers]
        
        if include_analysis:
            context = session.context or {}
            export_data["analysis_results"] = {
                "clusters": context.get("clusters", []),
                "landscape_analysis": context.get("landscape_analysis", {}),
                "data_extractions": context.get("data_extractions", []),
                "statistical_analysis": context.get("statistical_analysis", {}),
                "meta_analysis": context.get("meta_analysis", {}),
                "quality_assessment": context.get("quality_assessment", {}),
                "bias_assessment": context.get("bias_assessment", {})
            }
        
        # For this API response, we return the data structure
        # In a real implementation, you might save to a file and return a download URL
        return {
            "session_id": session_id,
            "export_format": format,
            "data": export_data,
            "message": "Data export prepared successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting session data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/refine-requirements")
async def refine_requirements(
    session_id: str,
    request: RequirementsRefinementRequest,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    refinement_service: RequirementsRefinementService = Depends(get_refinement_service)
):
    """Interactive requirements refinement using LLM."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        if request.action == "start":
            # Start the refinement process
            result = await refinement_service.start_requirements_refinement(
                title=request.title or "",
                description=request.description or "",
                research_question=request.research_question or "",
                additional_context=request.additional_context
            )
            
            return result
            
        elif request.action == "continue":
            # Continue the refinement conversation
            result = await refinement_service.continue_refinement(
                stage=request.stage or "general",
                user_response=request.user_response or "",
                current_requirements=request.current_requirements or {},
                conversation_history=request.conversation_history or []
            )
            
            return result
            
        else:
            raise HTTPException(status_code=400, detail="Invalid action. Use 'start' or 'continue'.")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in requirements refinement: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/finalize-requirements")
async def finalize_requirements(
    session_id: str,
    request: FinalizeRequirementsRequest,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    refinement_service: RequirementsRefinementService = Depends(get_refinement_service)
):
    """Finalize requirements and prepare for literature search."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Research session not found")
        
        # Extract structured requirements from conversation
        current_requirements = session.context.get("research_requirements", {})
        
        result = await refinement_service.extract_structured_requirements(
            conversation_history=request.conversation_history,
            current_requirements=current_requirements
        )
        
        if result.get("ready_for_search"):
            # Update session context with refined requirements
            context_updates = {
                "workflow_stage": "literature_search_ready",
                "refined_requirements": result["structured_requirements"],
                "refinement_completed": True,
                "refinement_timestamp": datetime.now().isoformat()
            }
            
            await chat_memory.update_session_context(session_id, context_updates)
            
            return {
                "session_id": session_id,
                "message": "Requirements finalized successfully",
                "structured_requirements": result["structured_requirements"],
                "ready_for_search": True,
                "next_step": "literature_search"
            }
        else:
            return {
                "session_id": session_id,
                "message": "Requirements extraction completed with issues",
                "structured_requirements": result["structured_requirements"],
                "ready_for_search": False,
                "error": result.get("error")
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finalizing requirements: {e}")
        raise HTTPException(status_code=500, detail=str(e))