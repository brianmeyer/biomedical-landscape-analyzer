"""Analysis and data extraction models."""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum

from pydantic import BaseModel, Field


class AnalysisType(str, Enum):
    """Types of analysis performed."""
    SCREENING = "screening"
    DATA_EXTRACTION = "data_extraction"
    CLUSTERING = "clustering"
    TREND_ANALYSIS = "trend_analysis"
    META_ANALYSIS = "meta_analysis"
    LANDSCAPE_MAPPING = "landscape_mapping"


class DataExtractionField(BaseModel):
    """Specification for data extraction fields."""
    name: str
    description: str
    data_type: str  # "string", "number", "boolean", "list", "date"
    required: bool = False
    validation_rules: Optional[Dict[str, Any]] = None


class DataExtraction(BaseModel):
    """Extracted data from a research paper."""
    id: str
    pmid: str
    research_session_id: str
    
    # Extracted fields
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    extraction_schema: List[DataExtractionField] = Field(default_factory=list)
    
    # Quality and confidence
    confidence_score: Optional[float] = None
    extraction_quality: Optional[str] = None  # "high", "medium", "low"
    reviewer_notes: Optional[str] = None
    
    # Metadata
    extracted_at: datetime = Field(default_factory=datetime.now)
    extracted_by: Optional[str] = None  # agent or user ID
    validated: bool = False
    validated_by: Optional[str] = None
    validated_at: Optional[datetime] = None


class LandscapeCluster(BaseModel):
    """A cluster of related papers in the landscape."""
    id: str
    name: str
    description: Optional[str] = None
    papers: List[str] = Field(default_factory=list)  # PMIDs
    keywords: List[str] = Field(default_factory=list)
    mesh_terms: List[str] = Field(default_factory=list)
    
    # Cluster properties
    size: int = 0
    density: Optional[float] = None
    coherence_score: Optional[float] = None
    
    # Temporal analysis
    earliest_paper: Optional[str] = None
    latest_paper: Optional[str] = None
    trend_direction: Optional[str] = None  # "increasing", "decreasing", "stable"


class LandscapeInsight(BaseModel):
    """High-level insights from landscape analysis."""
    id: str
    research_session_id: str
    insight_type: str  # "gap", "trend", "cluster", "recommendation"
    title: str
    description: str
    
    # Supporting evidence
    supporting_papers: List[str] = Field(default_factory=list)  # PMIDs
    evidence_strength: Optional[str] = None  # "strong", "moderate", "weak"
    
    # Metadata
    generated_at: datetime = Field(default_factory=datetime.now)
    confidence_score: Optional[float] = None
    reviewed: bool = False
    user_rating: Optional[int] = None  # 1-5 scale


class AnalysisResult(BaseModel):
    """Complete analysis results for a research session."""
    id: str
    research_session_id: str
    analysis_type: AnalysisType
    
    # Results
    summary: str
    key_findings: List[str] = Field(default_factory=list)
    clusters: List[LandscapeCluster] = Field(default_factory=list)
    insights: List[LandscapeInsight] = Field(default_factory=list)
    extractions: List[DataExtraction] = Field(default_factory=list)
    
    # Statistics
    papers_analyzed: int = 0
    quality_score: Optional[float] = None
    completeness_score: Optional[float] = None
    
    # Visualizations
    charts: Dict[str, Any] = Field(default_factory=dict)
    network_graph: Optional[Dict[str, Any]] = None
    
    # Export formats
    export_formats: List[str] = Field(default=["json", "csv", "pdf"])
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    analysis_duration: Optional[float] = None  # seconds
    version: str = "1.0"