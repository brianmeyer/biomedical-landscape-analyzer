"""Research-related data models."""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

from pydantic import BaseModel, Field


class StudyType(str, Enum):
    """Supported study types for filtering."""
    CLINICAL_TRIAL = "clinical_trial"
    REVIEW = "review"
    META_ANALYSIS = "meta_analysis"
    CASE_STUDY = "case_study"
    OBSERVATIONAL = "observational"
    EXPERIMENTAL = "experimental"
    ALL = "all"


class ResearchQuestion(BaseModel):
    """A structured research question with context."""
    id: str
    question: str
    context: Optional[str] = None
    pico_elements: Optional[Dict[str, str]] = Field(
        default=None,
        description="Population, Intervention, Comparison, Outcome elements"
    )
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class SearchCriteria(BaseModel):
    """Criteria for filtering PubMed searches."""
    mesh_terms: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    authors: List[str] = Field(default_factory=list)
    journals: List[str] = Field(default_factory=list)
    study_types: List[StudyType] = Field(default_factory=list)
    date_range: Optional[Dict[str, str]] = None  # {"from": "2020", "to": "2023"}
    language: List[str] = Field(default=["english"])
    max_results: int = Field(default=1000)


class PubMedQuery(BaseModel):
    """A structured PubMed query with its components."""
    id: str
    research_question_id: str
    query_string: str
    criteria: SearchCriteria
    created_at: datetime = Field(default_factory=datetime.now)
    executed_at: Optional[datetime] = None
    result_count: Optional[int] = None


class PubMedResult(BaseModel):
    """Individual PubMed search result."""
    pmid: str
    title: str
    abstract: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    journal: str
    publication_date: Optional[str] = None
    doi: Optional[str] = None
    pmc_id: Optional[str] = None
    mesh_terms: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    study_type: Optional[str] = None
    citation_count: Optional[int] = None
    
    # Analysis fields
    relevance_score: Optional[float] = None
    inclusion_decision: Optional[bool] = None
    exclusion_reason: Optional[str] = None
    extracted_data: Optional[Dict[str, Any]] = None
    
    # Vector embedding
    embedding: Optional[List[float]] = None
    
    # Metadata
    retrieved_at: datetime = Field(default_factory=datetime.now)
    full_text_available: bool = False
    full_text_url: Optional[str] = None


class ResearchSession(BaseModel):
    """A complete research session with all components."""
    id: str
    title: str
    description: Optional[str] = None
    research_questions: List[ResearchQuestion] = Field(default_factory=list)
    queries: List[PubMedQuery] = Field(default_factory=list)
    results: List[PubMedResult] = Field(default_factory=list)
    
    # Session metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: Optional[str] = None
    status: str = Field(default="active")  # active, completed, archived
    
    # Analysis summary
    total_papers_found: int = 0
    papers_included: int = 0
    papers_excluded: int = 0
    last_search_date: Optional[datetime] = None