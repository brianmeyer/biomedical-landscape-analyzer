"""Analysis and data processing endpoints."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel

from models.analysis_models import AnalysisType, DataExtractionField
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from services.groq_service import GroqService

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependencies
async def get_chat_memory():
    from api.main import chat_memory
    return chat_memory

async def get_vector_memory():
    from api.main import vector_memory
    return vector_memory

async def get_groq_service():
    return GroqService()


# Pydantic models for request/response
class ClusteringRequest(BaseModel):
    n_clusters: Optional[int] = None
    algorithm: str = "kmeans"
    min_papers_per_cluster: int = 2


class DataExtractionRequest(BaseModel):
    extraction_schema: List[Dict[str, Any]]
    batch_size: int = 5
    quality_threshold: float = 0.5


class ScreeningRequest(BaseModel):
    inclusion_criteria: List[str]
    exclusion_criteria: List[str]
    confidence_threshold: float = 0.7


class MetaAnalysisRequest(BaseModel):
    outcome_measure: str
    effect_size_type: str = "mean_difference"
    random_effects: bool = True


@router.post("/sessions/{session_id}/clustering")
async def perform_clustering_analysis(
    session_id: str,
    request: ClusteringRequest,
    background_tasks: BackgroundTasks,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory)
):
    """Perform clustering analysis on session papers."""
    try:
        # Check if session exists
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get papers
        papers = await vector_memory.get_session_papers(session_id)
        
        if len(papers) < 3:
            raise HTTPException(
                status_code=400, 
                detail="Need at least 3 papers for clustering analysis"
            )
        
        # Start clustering analysis as background task
        background_tasks.add_task(
            _perform_clustering_background,
            session_id,
            papers,
            request,
            chat_memory
        )
        
        return {
            "session_id": session_id,
            "message": "Clustering analysis started",
            "total_papers": len(papers),
            "parameters": request.dict(),
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting clustering analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _perform_clustering_background(
    session_id: str,
    papers: List[Any],
    request: ClusteringRequest,
    chat_memory: ChatMemory
):
    """Background task to perform clustering analysis."""
    try:
        # This would use the landscape agent's clustering functionality
        # For now, we'll simulate the process
        
        import asyncio
        import numpy as np
        from sklearn.cluster import KMeans
        from collections import Counter
        
        # Extract embeddings
        embeddings = []
        valid_papers = []
        
        for paper in papers:
            if paper.embedding:
                embeddings.append(paper.embedding)
                valid_papers.append(paper)
        
        if len(embeddings) < request.min_papers_per_cluster:
            await chat_memory.update_session_context(session_id, {
                "clustering_error": "Insufficient papers with embeddings for clustering"
            })
            return
        
        # Perform clustering
        n_clusters = request.n_clusters or min(len(valid_papers) // 3, 8)
        n_clusters = max(n_clusters, 2)
        
        embeddings_array = np.array(embeddings)
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        cluster_labels = kmeans.fit_predict(embeddings_array)
        
        # Create cluster results
        clusters = []
        for i in range(n_clusters):
            cluster_papers = [
                paper for j, paper in enumerate(valid_papers) 
                if cluster_labels[j] == i
            ]
            
            if len(cluster_papers) < request.min_papers_per_cluster:
                continue
            
            # Extract common keywords
            all_keywords = []
            for paper in cluster_papers:
                all_keywords.extend(paper.keywords or [])
            
            top_keywords = [
                word for word, _ in Counter(all_keywords).most_common(10)
            ]
            
            cluster_data = {
                "id": f"cluster_{i}",
                "name": f"Cluster {i+1}: {', '.join(top_keywords[:3])}",
                "size": len(cluster_papers),
                "papers": [paper.pmid for paper in cluster_papers],
                "keywords": top_keywords,
                "coherence_score": 0.8  # Placeholder
            }
            
            clusters.append(cluster_data)
        
        # Update session context
        await chat_memory.update_session_context(session_id, {
            "clustering_results": {
                "clusters": clusters,
                "total_clusters": len(clusters),
                "total_papers_clustered": len(valid_papers),
                "algorithm": request.algorithm,
                "completed_at": datetime.now().isoformat()
            }
        })
        
        logger.info(f"Clustering analysis completed for session {session_id}")
        
    except Exception as e:
        logger.error(f"Error in clustering background task: {e}")
        await chat_memory.update_session_context(session_id, {
            "clustering_error": str(e)
        })


@router.get("/sessions/{session_id}/clustering")
async def get_clustering_results(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get clustering analysis results for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        clustering_results = context.get("clustering_results")
        clustering_error = context.get("clustering_error")
        
        if clustering_error:
            return {
                "session_id": session_id,
                "status": "error",
                "error": clustering_error
            }
        
        if not clustering_results:
            return {
                "session_id": session_id,
                "status": "not_started",
                "message": "Clustering analysis has not been performed"
            }
        
        return {
            "session_id": session_id,
            "status": "completed",
            "results": clustering_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting clustering results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/data-extraction")
async def perform_data_extraction(
    session_id: str,
    request: DataExtractionRequest,
    background_tasks: BackgroundTasks,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory),
    groq_service: GroqService = Depends(get_groq_service)
):
    """Perform data extraction on session papers."""
    try:
        # Check session and papers
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        papers = await vector_memory.get_session_papers(session_id)
        
        if not papers:
            raise HTTPException(status_code=400, detail="No papers found for data extraction")
        
        # Validate extraction schema
        if not request.extraction_schema:
            raise HTTPException(status_code=400, detail="Extraction schema is required")
        
        # Start data extraction as background task
        background_tasks.add_task(
            _perform_data_extraction_background,
            session_id,
            papers,
            request,
            chat_memory,
            groq_service
        )
        
        return {
            "session_id": session_id,
            "message": "Data extraction started",
            "total_papers": len(papers),
            "extraction_fields": len(request.extraction_schema),
            "batch_size": request.batch_size,
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting data extraction: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _perform_data_extraction_background(
    session_id: str,
    papers: List[Any],
    request: DataExtractionRequest,
    chat_memory: ChatMemory,
    groq_service: GroqService
):
    """Background task to perform data extraction."""
    try:
        import asyncio
        
        extractions = []
        
        # Process papers in batches
        for i in range(0, len(papers), request.batch_size):
            batch = papers[i:i + request.batch_size]
            batch_tasks = []
            
            for paper in batch:
                if paper.abstract:  # Only extract from papers with abstracts
                    task = groq_service.extract_data_from_abstract(
                        abstract=paper.abstract,
                        extraction_schema=request.extraction_schema,
                        title=paper.title
                    )
                    batch_tasks.append(task)
            
            if batch_tasks:
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                for j, result in enumerate(batch_results):
                    if isinstance(result, dict) and not isinstance(result, Exception):
                        paper_idx = i + j
                        if paper_idx < len(papers):
                            paper = papers[paper_idx]
                            
                            # Calculate confidence
                            filled_fields = len([v for v in result.values() if v is not None])
                            confidence = filled_fields / len(request.extraction_schema)
                            
                            extraction_data = {
                                "pmid": paper.pmid,
                                "extracted_fields": result,
                                "confidence_score": confidence,
                                "extraction_quality": "high" if confidence >= 0.8 else "medium" if confidence >= 0.5 else "low",
                                "extracted_at": datetime.now().isoformat()
                            }
                            
                            if confidence >= request.quality_threshold:
                                extractions.append(extraction_data)
        
        # Update session context
        await chat_memory.update_session_context(session_id, {
            "data_extraction_results": {
                "extractions": extractions,
                "total_extractions": len(extractions),
                "papers_processed": len(papers),
                "extraction_schema": request.extraction_schema,
                "quality_threshold": request.quality_threshold,
                "completed_at": datetime.now().isoformat()
            }
        })
        
        logger.info(f"Data extraction completed for session {session_id}")
        
    except Exception as e:
        logger.error(f"Error in data extraction background task: {e}")
        await chat_memory.update_session_context(session_id, {
            "data_extraction_error": str(e)
        })


@router.get("/sessions/{session_id}/data-extraction")
async def get_data_extraction_results(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get data extraction results for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        extraction_results = context.get("data_extraction_results")
        extraction_error = context.get("data_extraction_error")
        
        if extraction_error:
            return {
                "session_id": session_id,
                "status": "error",
                "error": extraction_error
            }
        
        if not extraction_results:
            return {
                "session_id": session_id,
                "status": "not_started",
                "message": "Data extraction has not been performed"
            }
        
        return {
            "session_id": session_id,
            "status": "completed",
            "results": extraction_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting data extraction results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/screening")
async def perform_screening_analysis(
    session_id: str,
    request: ScreeningRequest,
    background_tasks: BackgroundTasks,
    chat_memory: ChatMemory = Depends(get_chat_memory),
    vector_memory: VectorMemory = Depends(get_vector_memory),
    groq_service: GroqService = Depends(get_groq_service)
):
    """Perform automated screening of papers."""
    try:
        # Check session and papers
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        papers = await vector_memory.get_session_papers(session_id)
        
        if not papers:
            raise HTTPException(status_code=400, detail="No papers found for screening")
        
        if not request.inclusion_criteria:
            raise HTTPException(status_code=400, detail="Inclusion criteria are required")
        
        # Start screening as background task
        background_tasks.add_task(
            _perform_screening_background,
            session_id,
            papers,
            request,
            chat_memory,
            groq_service
        )
        
        return {
            "session_id": session_id,
            "message": "Paper screening started",
            "total_papers": len(papers),
            "inclusion_criteria": request.inclusion_criteria,
            "exclusion_criteria": request.exclusion_criteria,
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting screening: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _perform_screening_background(
    session_id: str,
    papers: List[Any],
    request: ScreeningRequest,
    chat_memory: ChatMemory,
    groq_service: GroqService
):
    """Background task to perform paper screening."""
    try:
        screening_results = {
            "included": [],
            "excluded": [],
            "uncertain": []
        }
        
        inclusion_criteria = " AND ".join(request.inclusion_criteria)
        exclusion_criteria = " AND ".join(request.exclusion_criteria)
        
        for paper in papers:
            if not paper.abstract:
                continue
            
            screening_decision = await groq_service.screen_abstract_relevance(
                abstract=paper.abstract,
                inclusion_criteria=inclusion_criteria,
                exclusion_criteria=exclusion_criteria,
                title=paper.title
            )
            
            decision_data = {
                "pmid": paper.pmid,
                "title": paper.title,
                "decision": screening_decision.get("decision", "exclude"),
                "confidence": screening_decision.get("confidence", 0.0),
                "reasoning": screening_decision.get("reasoning", ""),
                "criteria_met": screening_decision.get("criteria_met", []),
                "criteria_not_met": screening_decision.get("criteria_not_met", [])
            }
            
            if screening_decision.get("decision") == "include":
                if screening_decision.get("confidence", 0) >= request.confidence_threshold:
                    screening_results["included"].append(decision_data)
                else:
                    screening_results["uncertain"].append(decision_data)
            else:
                screening_results["excluded"].append(decision_data)
        
        # Calculate summary
        screening_summary = {
            "total_papers": len(papers),
            "included": len(screening_results["included"]),
            "excluded": len(screening_results["excluded"]),
            "uncertain": len(screening_results["uncertain"]),
            "inclusion_rate": len(screening_results["included"]) / len(papers) if papers else 0
        }
        
        # Update session context
        await chat_memory.update_session_context(session_id, {
            "screening_results": {
                "results": screening_results,
                "summary": screening_summary,
                "criteria": {
                    "inclusion": request.inclusion_criteria,
                    "exclusion": request.exclusion_criteria,
                    "confidence_threshold": request.confidence_threshold
                },
                "completed_at": datetime.now().isoformat()
            }
        })
        
        logger.info(f"Screening completed for session {session_id}")
        
    except Exception as e:
        logger.error(f"Error in screening background task: {e}")
        await chat_memory.update_session_context(session_id, {
            "screening_error": str(e)
        })


@router.get("/sessions/{session_id}/screening")
async def get_screening_results(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get screening results for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        screening_results = context.get("screening_results")
        screening_error = context.get("screening_error")
        
        if screening_error:
            return {
                "session_id": session_id,
                "status": "error",
                "error": screening_error
            }
        
        if not screening_results:
            return {
                "session_id": session_id,
                "status": "not_started",
                "message": "Screening has not been performed"
            }
        
        return {
            "session_id": session_id,
            "status": "completed",
            "results": screening_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting screening results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/meta-analysis")
async def perform_meta_analysis(
    session_id: str,
    request: MetaAnalysisRequest,
    background_tasks: BackgroundTasks,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Perform meta-analysis on extracted data."""
    try:
        # Check session and extracted data
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        extraction_results = context.get("data_extraction_results")
        
        if not extraction_results:
            raise HTTPException(
                status_code=400, 
                detail="No data extraction results found. Please perform data extraction first."
            )
        
        extractions = extraction_results.get("extractions", [])
        if len(extractions) < 2:
            raise HTTPException(
                status_code=400,
                detail="Need at least 2 studies with extracted data for meta-analysis"
            )
        
        # Start meta-analysis as background task
        background_tasks.add_task(
            _perform_meta_analysis_background,
            session_id,
            extractions,
            request,
            chat_memory
        )
        
        return {
            "session_id": session_id,
            "message": "Meta-analysis started",
            "total_studies": len(extractions),
            "outcome_measure": request.outcome_measure,
            "effect_size_type": request.effect_size_type,
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting meta-analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _perform_meta_analysis_background(
    session_id: str,
    extractions: List[Dict[str, Any]],
    request: MetaAnalysisRequest,
    chat_memory: ChatMemory
):
    """Background task to perform meta-analysis."""
    try:
        import numpy as np
        
        # Extract relevant data for meta-analysis
        studies = []
        
        for extraction in extractions:
            extracted_fields = extraction.get("extracted_fields", {})
            
            # Look for effect size and sample size data
            effect_size = extracted_fields.get("effect_size")
            sample_size = extracted_fields.get("sample_size")
            
            if effect_size is not None and sample_size is not None:
                try:
                    studies.append({
                        "pmid": extraction.get("pmid"),
                        "effect_size": float(effect_size),
                        "sample_size": int(sample_size),
                        "p_value": extracted_fields.get("p_value"),
                        "confidence_interval": extracted_fields.get("confidence_interval")
                    })
                except (ValueError, TypeError):
                    continue
        
        if len(studies) < 2:
            await chat_memory.update_session_context(session_id, {
                "meta_analysis_error": "Insufficient studies with valid effect size and sample size data"
            })
            return
        
        # Perform basic meta-analysis calculations
        effect_sizes = np.array([s["effect_size"] for s in studies])
        sample_sizes = np.array([s["sample_size"] for s in studies])
        
        # Calculate weights (inverse variance weighting)
        weights = sample_sizes / np.sum(sample_sizes)
        
        # Calculate pooled effect size
        pooled_effect = np.sum(effect_sizes * weights)
        
        # Calculate heterogeneity (simplified I²)
        weighted_mean_diff = (effect_sizes - pooled_effect) ** 2
        q_statistic = np.sum(weights * weighted_mean_diff)
        i_squared = max(0, ((q_statistic - (len(studies) - 1)) / q_statistic) * 100)
        
        # Calculate pooled standard error
        pooled_se = np.sqrt(1 / np.sum(weights * sample_sizes))
        
        # 95% confidence interval
        ci_lower = pooled_effect - 1.96 * pooled_se
        ci_upper = pooled_effect + 1.96 * pooled_se
        
        # Create results
        meta_results = {
            "pooled_effect_size": float(pooled_effect),
            "confidence_interval": [float(ci_lower), float(ci_upper)],
            "heterogeneity_i_squared": float(i_squared),
            "q_statistic": float(q_statistic),
            "number_of_studies": len(studies),
            "total_participants": int(np.sum(sample_sizes)),
            "individual_studies": studies,
            "outcome_measure": request.outcome_measure,
            "effect_size_type": request.effect_size_type,
            "random_effects": request.random_effects,
            "completed_at": datetime.now().isoformat()
        }
        
        # Update session context
        await chat_memory.update_session_context(session_id, {
            "meta_analysis_results": meta_results
        })
        
        logger.info(f"Meta-analysis completed for session {session_id}")
        
    except Exception as e:
        logger.error(f"Error in meta-analysis background task: {e}")
        await chat_memory.update_session_context(session_id, {
            "meta_analysis_error": str(e)
        })


@router.get("/sessions/{session_id}/meta-analysis")
async def get_meta_analysis_results(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get meta-analysis results for a session."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        meta_results = context.get("meta_analysis_results")
        meta_error = context.get("meta_analysis_error")
        
        if meta_error:
            return {
                "session_id": session_id,
                "status": "error",
                "error": meta_error
            }
        
        if not meta_results:
            return {
                "session_id": session_id,
                "status": "not_started",
                "message": "Meta-analysis has not been performed"
            }
        
        return {
            "session_id": session_id,
            "status": "completed",
            "results": meta_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting meta-analysis results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/analysis-summary")
async def get_analysis_summary(
    session_id: str,
    chat_memory: ChatMemory = Depends(get_chat_memory)
):
    """Get a comprehensive summary of all analyses performed."""
    try:
        session = await chat_memory.load_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        context = session.context or {}
        
        # Compile analysis status
        analysis_status = {
            "clustering": {
                "completed": bool(context.get("clustering_results")),
                "error": context.get("clustering_error"),
                "results_summary": None
            },
            "data_extraction": {
                "completed": bool(context.get("data_extraction_results")),
                "error": context.get("data_extraction_error"),
                "results_summary": None
            },
            "screening": {
                "completed": bool(context.get("screening_results")),
                "error": context.get("screening_error"),
                "results_summary": None
            },
            "meta_analysis": {
                "completed": bool(context.get("meta_analysis_results")),
                "error": context.get("meta_analysis_error"),
                "results_summary": None
            }
        }
        
        # Add summaries for completed analyses
        if analysis_status["clustering"]["completed"]:
            clustering = context["clustering_results"]
            analysis_status["clustering"]["results_summary"] = {
                "total_clusters": clustering.get("total_clusters", 0),
                "papers_clustered": clustering.get("total_papers_clustered", 0)
            }
        
        if analysis_status["data_extraction"]["completed"]:
            extraction = context["data_extraction_results"]
            analysis_status["data_extraction"]["results_summary"] = {
                "total_extractions": extraction.get("total_extractions", 0),
                "papers_processed": extraction.get("papers_processed", 0)
            }
        
        if analysis_status["screening"]["completed"]:
            screening = context["screening_results"]
            summary = screening.get("summary", {})
            analysis_status["screening"]["results_summary"] = {
                "included": summary.get("included", 0),
                "excluded": summary.get("excluded", 0),
                "uncertain": summary.get("uncertain", 0),
                "inclusion_rate": summary.get("inclusion_rate", 0)
            }
        
        if analysis_status["meta_analysis"]["completed"]:
            meta = context["meta_analysis_results"]
            analysis_status["meta_analysis"]["results_summary"] = {
                "studies_included": meta.get("number_of_studies", 0),
                "total_participants": meta.get("total_participants", 0),
                "pooled_effect": meta.get("pooled_effect_size", 0),
                "heterogeneity": meta.get("heterogeneity_i_squared", 0)
            }
        
        # Calculate overall progress
        completed_analyses = len([
            analysis for analysis in analysis_status.values() 
            if analysis["completed"]
        ])
        total_possible_analyses = len(analysis_status)
        progress_percentage = (completed_analyses / total_possible_analyses) * 100
        
        return {
            "session_id": session_id,
            "analysis_status": analysis_status,
            "overall_progress": {
                "completed_analyses": completed_analyses,
                "total_possible_analyses": total_possible_analyses,
                "progress_percentage": progress_percentage
            },
            "recommendations": _generate_analysis_recommendations(analysis_status)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analysis summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _generate_analysis_recommendations(analysis_status: Dict[str, Any]) -> List[str]:
    """Generate recommendations for next analysis steps."""
    recommendations = []
    
    if not analysis_status["clustering"]["completed"]:
        recommendations.append("Perform clustering analysis to identify research themes")
    
    if not analysis_status["data_extraction"]["completed"]:
        recommendations.append("Extract structured data from papers for quantitative analysis")
    elif analysis_status["data_extraction"]["completed"] and not analysis_status["meta_analysis"]["completed"]:
        recommendations.append("Consider meta-analysis if extracted data includes quantitative outcomes")
    
    if not analysis_status["screening"]["completed"]:
        recommendations.append("Perform systematic screening to identify relevant papers")
    
    if all(status["completed"] for status in analysis_status.values()):
        recommendations.append("All analyses completed - ready for synthesis and report generation")
    
    return recommendations