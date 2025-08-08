"""PubMed search and literature retrieval endpoints."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel

from models.research_models import SearchCriteria, StudyType, PubMedQuery, PubMedResult
from services.pubmed_service import PubMedService
from services.requirements_refinement_service import RequirementsRefinementService
from services.groq_service import GroqService
from db.vector_memory import VectorMemory
from db.chat_memory import ChatMemory

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependencies
async def get_pubmed_service():
    return PubMedService()

async def get_vector_memory():
    from api.main import vector_memory
    return vector_memory

async def get_chat_memory():
    from api.main import chat_memory
    return chat_memory

async def get_groq_service():
    from api.main import groq_service
    return groq_service

async def get_refinement_service():
    groq_service = await get_groq_service()
    return RequirementsRefinementService(groq_service)


# Pydantic models for request/response
class SearchRequest(BaseModel):
    keywords: List[str] = []
    mesh_terms: List[str] = []
    authors: List[str] = []
    journals: List[str] = []
    study_types: List[str] = []
    date_range: Optional[Dict[str, str]] = None
    language: List[str] = ["english"]
    max_results: int = 1000
    fetch_abstracts: bool = True


class SearchResponse(BaseModel):
    search_id: str
    query_string: str
    total_results: int
    fetched_results: int
    papers: List[Dict[str, Any]]
    search_criteria: Dict[str, Any]
    executed_at: str
    execution_time: Optional[float] = None


class PaperDetailsRequest(BaseModel):
    pmids: List[str]
    include_full_text: bool = False


@router.post("/search/{session_id}", response_model=SearchResponse)
async def execute_search(
    session_id: str,
    search_request: SearchRequest,
    background_tasks: BackgroundTasks,
    pubmed_service: PubMedService = Depends(get_pubmed_service),
    vector_memory: VectorMemory = Depends(get_vector_memory),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Execute a PubMed search and store results."""
    try:
        start_time = datetime.now()
        
        # Build search criteria
        study_types = []
        for st in search_request.study_types:
            try:
                study_types.append(StudyType(st))
            except ValueError:
                logger.warning(f"Unknown study type: {st}")
        
        criteria = SearchCriteria(
            keywords=search_request.keywords,
            mesh_terms=search_request.mesh_terms,
            authors=search_request.authors,
            journals=search_request.journals,
            study_types=study_types or [StudyType.ALL],
            date_range=search_request.date_range,
            language=search_request.language,
            max_results=min(search_request.max_results, 5000)  # Cap at 5000
        )
        
        # Execute search
        async with pubmed_service as service:
            results, query_string = await service.search_and_fetch(
                criteria=criteria,
                fetch_full_text=False  # Can be made configurable
            )
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Store results in vector memory (background task)
        if results:
            background_tasks.add_task(
                vector_memory.store_papers,
                results,
                session_id
            )
        
        # Update session context
        search_record = {
            "query": query_string,
            "criteria": criteria.dict(),
            "results_count": len(results),
            "executed_at": start_time.isoformat(),
            "execution_time": execution_time
        }
        
        background_tasks.add_task(
            chat_memory.update_session_context,
            session_id,
            {
                "last_search": search_record,
                f"search_{start_time.strftime('%Y%m%d_%H%M%S')}": search_record
            }
        )
        
        # Format response
        papers_data = []
        for paper in results:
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
                "relevance_score": paper.relevance_score
            }
            
            if search_request.fetch_abstracts:
                paper_dict["abstract"] = paper.abstract
            
            papers_data.append(paper_dict)
        
        search_id = f"{session_id}_{start_time.strftime('%Y%m%d_%H%M%S')}"
        
        return SearchResponse(
            search_id=search_id,
            query_string=query_string,
            total_results=len(results),
            fetched_results=len(results),
            papers=papers_data,
            search_criteria=criteria.dict(),
            executed_at=start_time.isoformat(),
            execution_time=execution_time
        )
        
    except Exception as e:
        logger.error(f"Error executing search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/searches")
async def get_search_history(
    session_id: str,
    limit: int = Query(20, ge=1, le=100),
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get search history for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        
        # Extract search history
        searches = []
        for key, value in context.items():
            if key.startswith("search_") and isinstance(value, dict):
                searches.append({
                    "search_id": key,
                    "query": value.get("query", ""),
                    "results_count": value.get("results_count", 0),
                    "executed_at": value.get("executed_at", ""),
                    "execution_time": value.get("execution_time", 0),
                    "criteria": value.get("criteria", {})
                })
        
        # Sort by execution time (newest first)
        searches.sort(key=lambda x: x.get("executed_at", ""), reverse=True)
        
        # Apply limit
        searches = searches[:limit]
        
        return {
            "session_id": session_id,
            "searches": searches,
            "total_searches": len(searches)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting search history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/paper-details", response_model=Dict[str, Any])
async def get_paper_details(
    request: PaperDetailsRequest,
    pubmed_service: PubMedService = Depends(get_pubmed_service)
):
    """Get detailed information for specific papers."""
    try:
        if not request.pmids:
            raise HTTPException(status_code=400, detail="At least one PMID is required")
        
        if len(request.pmids) > 100:
            raise HTTPException(status_code=400, detail="Maximum 100 PMIDs allowed per request")
        
        # Fetch paper details
        async with pubmed_service as service:
            papers = await service.fetch_article_details(request.pmids)
            
            # Get full text if requested
            if request.include_full_text:
                for paper in papers:
                    if paper.pmc_id:
                        full_text = await service.get_full_text_if_available(paper.pmc_id)
                        if full_text:
                            if not paper.extracted_data:
                                paper.extracted_data = {}
                            paper.extracted_data["full_text"] = full_text
        
        # Format response
        papers_data = []
        for paper in papers:
            paper_dict = paper.dict()
            papers_data.append(paper_dict)
        
        return {
            "requested_pmids": request.pmids,
            "found_papers": len(papers_data),
            "papers": papers_data,
            "include_full_text": request.include_full_text
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting paper details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/papers/{pmid}")
async def get_session_paper(
    session_id: str,
    pmid: str,
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Get a specific paper from session storage."""
    try:
        papers = await vector_memory.get_session_papers(session_id)
        
        # Find the specific paper
        paper = None
        for p in papers:
            if p.pmid == pmid:
                paper = p
                break
        
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found in session")
        
        return {
            "session_id": session_id,
            "paper": paper.dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session paper: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/papers/{pmid}/screening")
async def screen_paper(
    session_id: str,
    pmid: str,
    decision: str = Query(..., regex="^(include|exclude)$"),
    reason: Optional[str] = None,
    confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Screen a paper for inclusion/exclusion."""
    try:
        papers = await vector_memory.get_session_papers(session_id)
        
        # Find and update the paper
        paper = None
        for p in papers:
            if p.pmid == pmid:
                paper = p
                break
        
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found in session")
        
        # Update screening decision
        paper.inclusion_decision = decision == "include"
        if reason:
            paper.exclusion_reason = reason
        if confidence is not None:
            paper.relevance_score = confidence
        
        # Update in vector memory
        await vector_memory.update_paper(paper, session_id)
        
        return {
            "session_id": session_id,
            "pmid": pmid,
            "decision": decision,
            "reason": reason,
            "confidence": confidence,
            "message": "Paper screening updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error screening paper: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/similar-papers")
async def find_similar_papers(
    session_id: str,
    reference_pmid: str,
    limit: int = Query(10, ge=1, le=50),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Find papers similar to a reference paper."""
    try:
        similar_papers = await vector_memory.find_similar_papers(
            paper_pmid=reference_pmid,
            session_id=session_id,
            n_results=limit
        )
        
        return {
            "session_id": session_id,
            "reference_pmid": reference_pmid,
            "similar_papers": similar_papers,
            "total_found": len(similar_papers)
        }
        
    except Exception as e:
        logger.error(f"Error finding similar papers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/semantic-search")
async def semantic_search(
    session_id: str,
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Perform semantic search across session papers."""
    try:
        search_results = await vector_memory.semantic_search(
            query=query,
            session_id=session_id,
            n_results=limit
        )
        
        return {
            "session_id": session_id,
            "query": query,
            "results": search_results,
            "total_found": len(search_results)
        }
        
    except Exception as e:
        logger.error(f"Error performing semantic search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search-suggestions")
async def get_search_suggestions(
    research_question: str = Query(..., min_length=10),
    pubmed_service: PubMedService = Depends(get_pubmed_service)
):
    """Get search term suggestions for a research question."""
    try:
        # This would use a service to generate search suggestions
        # For now, we'll return a basic response
        
        # Extract potential keywords from research question
        words = research_question.lower().split()
        
        # Basic keyword extraction (in a real implementation, you'd use NLP)
        keywords = []
        mesh_terms = []
        
        # Medical terms that might be MeSH
        medical_indicators = [
            "treatment", "therapy", "intervention", "diagnosis", "disease", 
            "syndrome", "medication", "drug", "cancer", "diabetes", "hypertension"
        ]
        
        for word in words:
            if len(word) > 3 and word not in ["with", "from", "this", "that", "they", "their"]:
                if any(indicator in word for indicator in medical_indicators):
                    mesh_terms.append(word.capitalize())
                else:
                    keywords.append(word)
        
        return {
            "research_question": research_question,
            "suggested_keywords": keywords[:10],
            "suggested_mesh_terms": mesh_terms[:5],
            "suggested_study_types": ["clinical_trial", "review", "observational"],
            "suggested_date_range": {
                "from": "2020",
                "to": "2024"
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating search suggestions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/validate-pmids")
async def validate_pmids(
    pmids: str = Query(..., description="Comma-separated PMIDs"),
    pubmed_service: PubMedService = Depends(get_pubmed_service)
):
    """Validate a list of PMIDs."""
    try:
        pmid_list = [pmid.strip() for pmid in pmids.split(",") if pmid.strip()]
        
        if not pmid_list:
            raise HTTPException(status_code=400, detail="No PMIDs provided")
        
        if len(pmid_list) > 100:
            raise HTTPException(status_code=400, detail="Maximum 100 PMIDs allowed")
        
        # Validate PMIDs by attempting to fetch basic info
        async with pubmed_service as service:
            valid_papers = await service.fetch_article_details(pmid_list)
        
        valid_pmids = [paper.pmid for paper in valid_papers]
        invalid_pmids = [pmid for pmid in pmid_list if pmid not in valid_pmids]
        
        return {
            "requested_pmids": pmid_list,
            "valid_pmids": valid_pmids,
            "invalid_pmids": invalid_pmids,
            "total_requested": len(pmid_list),
            "total_valid": len(valid_pmids),
            "total_invalid": len(invalid_pmids)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating PMIDs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/search-analytics")
async def get_search_analytics(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Get search analytics for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        papers = await vector_memory.get_session_papers(session_id)
        
        # Collect search statistics
        search_count = len([k for k in context.keys() if k.startswith("search_")])
        
        # Paper statistics
        total_papers = len(papers)
        included_papers = len([p for p in papers if p.inclusion_decision == True])
        excluded_papers = len([p for p in papers if p.inclusion_decision == False])
        
        # Journal analysis
        journal_counts = {}
        for paper in papers:
            journal = paper.journal or "Unknown"
            journal_counts[journal] = journal_counts.get(journal, 0) + 1
        
        # Year analysis
        year_counts = {}
        for paper in papers:
            if paper.publication_date:
                try:
                    year = paper.publication_date.split()[-1]
                    year_counts[year] = year_counts.get(year, 0) + 1
                except (IndexError, ValueError):
                    continue
        
        # Study type analysis
        study_type_counts = {}
        for paper in papers:
            study_type = paper.study_type or "Unknown"
            study_type_counts[study_type] = study_type_counts.get(study_type, 0) + 1
        
        return {
            "session_id": session_id,
            "search_statistics": {
                "total_searches": search_count,
                "total_papers_found": total_papers,
                "papers_included": included_papers,
                "papers_excluded": excluded_papers,
                "papers_pending": total_papers - included_papers - excluded_papers,
                "inclusion_rate": included_papers / total_papers if total_papers > 0 else 0
            },
            "distributions": {
                "top_journals": dict(list(journal_counts.items())[:10]),
                "publication_years": year_counts,
                "study_types": study_type_counts
            },
            "last_search": context.get("last_search", {})
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting search analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Additional models for search parameter extraction
class ExtractSearchParametersRequest(BaseModel):
    session_id: str
    refined_requirements: str


@router.post("/extract-search-parameters")
async def extract_search_parameters(
    request: ExtractSearchParametersRequest,
    refinement_service: RequirementsRefinementService = Depends(get_refinement_service)
):
    """Extract search parameters from refined requirements text using LLM."""
    try:
        # Use LLM to parse the refined requirements and extract search parameters
        prompt = f"""
        You are a biomedical research search expert. Given the following refined research requirements, 
        extract and structure the key information for conducting a systematic literature search.
        
        Refined Requirements:
        {request.refined_requirements}
        
        Please extract and return a structured JSON response with the following fields:
        
        1. keywords: List of main search keywords and phrases
        2. mesh_terms: List of relevant MeSH (Medical Subject Headings) terms
        3. study_types: List of relevant study types (clinical_trial, review, meta_analysis, case_study, observational, experimental)
        4. inclusion_criteria: List of key inclusion criteria
        5. exclusion_criteria: List of key exclusion criteria
        6. date_range: Recommended date range (if mentioned) as {{"from": "YYYY", "to": "YYYY"}}
        7. max_results: Suggested maximum number of results (default 1000)
        
        Focus on extracting specific, searchable terms that would be effective in PubMed searches.
        Be comprehensive but avoid overly broad terms that would return too many irrelevant results.
        
        Return only the JSON structure, no additional text.
        """
        
        messages = [{"role": "user", "content": prompt}]
        response_text = await refinement_service.groq_service.generate_response(
            messages=messages,
            max_tokens=1500,
            temperature=0.3  # Lower temperature for more structured output
        )
        
        # Try to parse the JSON response
        import json
        try:
            # Clean the response text to extract JSON
            clean_response = response_text.strip()
            if clean_response.startswith("```json"):
                clean_response = clean_response[7:]
            if clean_response.endswith("```"):
                clean_response = clean_response[:-3]
            clean_response = clean_response.strip()
            
            extracted_params = json.loads(clean_response)
            
            # Validate and set defaults
            search_params = {
                "keywords": extracted_params.get("keywords", []),
                "mesh_terms": extracted_params.get("mesh_terms", []),
                "study_types": extracted_params.get("study_types", ["clinical_trial", "review"]),
                "inclusion_criteria": extracted_params.get("inclusion_criteria", []),
                "exclusion_criteria": extracted_params.get("exclusion_criteria", []),
                "date_range": extracted_params.get("date_range"),
                "max_results": extracted_params.get("max_results", 1000),
                "language": ["english"],
                "fetch_abstracts": True
            }
            
            return search_params
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from LLM response: {e}")
            
            # Fallback: extract basic keywords from text
            fallback_params = {
                "keywords": [],
                "mesh_terms": [],
                "study_types": ["clinical_trial", "review", "meta_analysis"],
                "inclusion_criteria": [],
                "exclusion_criteria": [],
                "max_results": 1000,
                "language": ["english"],
                "fetch_abstracts": True
            }
            
            # Simple keyword extraction from requirements text
            import re
            words = re.findall(r'\b[A-Za-z]{4,}\b', request.refined_requirements.lower())
            # Filter common words and take unique medical-sounding terms
            medical_keywords = list(set([
                word for word in words 
                if word not in ['this', 'that', 'with', 'from', 'they', 'have', 'been', 'will', 'study', 'research', 'analysis', 'patients', 'treatment']
                and len(word) > 3
            ]))[:10]  # Take first 10
            
            fallback_params["keywords"] = medical_keywords
            
            return fallback_params
            
    except Exception as e:
        logger.error(f"Error extracting search parameters: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to extract search parameters: {str(e)}")