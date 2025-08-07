"""Data Processing Agent for data extraction, analysis, and visualization."""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np
from collections import defaultdict, Counter

from models.chat_models import AgentType
from models.research_models import PubMedResult
from models.analysis_models import (
    DataExtraction, DataExtractionField, AnalysisResult,
    AnalysisType, LandscapeInsight
)
from services.groq_service import GroqService
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from config.settings import settings
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class DataProcessingAgent(BaseAgent):
    """Agent specialized in data extraction, processing, and analysis."""
    
    def __init__(
        self,
        groq_service: GroqService,
        chat_memory: ChatMemory,
        vector_memory: VectorMemory
    ):
        system_prompt = """You are a specialized Data Processing Agent for biomedical research analysis. Your role is to:

1. Extract structured data from research papers using advanced LLM techniques
2. Perform meta-analysis of research findings and statistics
3. Generate comprehensive summaries and reports
4. Create data visualizations and statistical analyses
5. Handle data export to multiple formats (CSV, JSON, PDF)
6. Validate and quality-check extracted data
7. Perform statistical analysis and significance testing

You have access to:
- Advanced data extraction schemas for biomedical research
- Statistical analysis capabilities for meta-analysis
- Export utilities for various data formats
- Visualization generation tools
- Data validation and quality assessment tools

Your analysis should be rigorous, statistically sound, and suitable for systematic reviews and meta-analyses."""
        
        super().__init__(
            agent_type=AgentType.DATA_PROCESSING,
            groq_service=groq_service,
            chat_memory=chat_memory,
            system_prompt=system_prompt
        )
        
        self.vector_memory = vector_memory
        self.extraction_schemas = self._initialize_extraction_schemas()
    
    def _initialize_extraction_schemas(self) -> Dict[str, List[DataExtractionField]]:
        """Initialize predefined data extraction schemas."""
        return {
            "clinical_trial": [
                DataExtractionField(
                    name="study_population",
                    description="Number and characteristics of study participants",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="intervention",
                    description="Description of the intervention or treatment",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="control_group",
                    description="Description of control or comparison group",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="primary_outcome",
                    description="Primary outcome measure",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="sample_size",
                    description="Total number of participants",
                    data_type="number",
                    required=True
                ),
                DataExtractionField(
                    name="study_duration",
                    description="Length of study follow-up",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="effect_size",
                    description="Effect size or statistical measure of intervention impact",
                    data_type="number",
                    required=False
                ),
                DataExtractionField(
                    name="p_value",
                    description="Statistical significance (p-value)",
                    data_type="number",
                    required=False
                ),
                DataExtractionField(
                    name="confidence_interval",
                    description="Confidence interval for primary outcome",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="adverse_events",
                    description="Reported adverse events or side effects",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="study_quality",
                    description="Quality assessment (high/medium/low)",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="randomization_method",
                    description="Method of randomization if applicable",
                    data_type="string",
                    required=False
                )
            ],
            "observational": [
                DataExtractionField(
                    name="study_design",
                    description="Study design (cohort, case-control, cross-sectional)",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="sample_size",
                    description="Number of participants or cases",
                    data_type="number",
                    required=True
                ),
                DataExtractionField(
                    name="exposure",
                    description="Exposure or risk factor being studied",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="outcome",
                    description="Outcome or endpoint measured",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="odds_ratio",
                    description="Odds ratio or relative risk",
                    data_type="number",
                    required=False
                ),
                DataExtractionField(
                    name="confounders_adjusted",
                    description="Confounding variables adjusted for",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="follow_up_duration",
                    description="Length of follow-up for cohort studies",
                    data_type="string",
                    required=False
                )
            ],
            "systematic_review": [
                DataExtractionField(
                    name="search_strategy",
                    description="Database search strategy and terms",
                    data_type="string",
                    required=True
                ),
                DataExtractionField(
                    name="studies_included",
                    description="Number of studies included in review",
                    data_type="number",
                    required=True
                ),
                DataExtractionField(
                    name="total_participants",
                    description="Total number of participants across studies",
                    data_type="number",
                    required=False
                ),
                DataExtractionField(
                    name="quality_assessment_tool",
                    description="Tool used for quality assessment",
                    data_type="string",
                    required=False
                ),
                DataExtractionField(
                    name="heterogeneity",
                    description="Measure of heterogeneity (I² statistic)",
                    data_type="number",
                    required=False
                ),
                DataExtractionField(
                    name="pooled_effect",
                    description="Pooled effect size from meta-analysis",
                    data_type="number",
                    required=False
                )
            ]
        }
    
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate data processing response."""
        last_message = conversation_context[-1]["content"] if conversation_context else ""
        
        # Check what type of processing is requested
        processing_keywords = {
            "extract": self._handle_data_extraction,
            "analyze": self._handle_statistical_analysis,
            "summarize": self._handle_summary_generation,
            "export": self._handle_data_export,
            "validate": self._handle_data_validation,
            "meta-analysis": self._handle_meta_analysis,
            "visualize": self._handle_visualization,
            "quality": self._handle_quality_assessment,
            "bias": self._handle_bias_assessment,
            "forest": self._handle_forest_plot,
            "funnel": self._handle_funnel_plot
        }
        
        for keyword, handler in processing_keywords.items():
            if keyword in last_message.lower():
                return await handler(session_id, last_message, context)
        
        # Default response for general questions
        return await self.groq_service.generate_response(
            messages=conversation_context,
            temperature=0.2,
            max_tokens=800
        )
    
    async def _handle_data_extraction(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle data extraction request."""
        try:
            # Get papers from session
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not papers:
                return "No papers found for data extraction. Please search for papers first."
            
            # Determine extraction schema
            extraction_type = await self._determine_extraction_type(message, papers)
            schema = self.extraction_schemas.get(extraction_type, self.extraction_schemas["clinical_trial"])
            
            # Perform data extraction
            extractions = await self._extract_data_from_papers(papers, schema, session_id)
            
            # Store extractions in session context
            await self._update_session_context(session_id, {
                "data_extractions": [ext.dict() for ext in extractions],
                "extraction_schema": [field.dict() for field in schema],
                "extraction_type": extraction_type
            })
            
            return await self._generate_extraction_summary(extractions, extraction_type, len(papers))
            
        except Exception as e:
            logger.error(f"Error in data extraction: {e}")
            return f"I encountered an error during data extraction: {str(e)}. Please try again."
    
    async def _handle_statistical_analysis(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle statistical analysis request."""
        try:
            # Get extraction data from session
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context.get("data_extractions"):
                return "No extracted data found for analysis. Please perform data extraction first."
            
            extractions = [
                DataExtraction(**ext) for ext in session.context["data_extractions"]
            ]
            
            # Perform statistical analysis
            analysis_results = await self._perform_statistical_analysis(extractions, session_id)
            
            # Update session context
            await self._update_session_context(session_id, {
                "statistical_analysis": analysis_results
            })
            
            return await self._generate_statistical_summary(analysis_results)
            
        except Exception as e:
            logger.error(f"Error in statistical analysis: {e}")
            return f"I encountered an error during statistical analysis: {str(e)}. Please try again."
    
    async def _handle_summary_generation(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle summary generation request."""
        try:
            # Get all session data
            session = await self.chat_memory.load_session(session_id)
            papers = await self.vector_memory.get_session_papers(session_id)
            
            summary_data = {
                "total_papers": len(papers),
                "extractions": session.context.get("data_extractions", []) if session else [],
                "analysis": session.context.get("statistical_analysis", {}) if session else {},
                "research_requirements": session.context.get("research_requirements", {}) if session else {}
            }
            
            # Generate comprehensive summary
            summary = await self._generate_comprehensive_summary(summary_data, session_id)
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return f"I encountered an error generating the summary: {str(e)}. Please try again."
    
    async def _handle_data_export(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle data export request."""
        try:
            # Determine export format
            export_format = await self._determine_export_format(message)
            
            # Get session data
            session = await self.chat_memory.load_session(session_id)
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not papers:
                return "No data available for export. Please search for and analyze papers first."
            
            # Perform export
            export_path = await self._export_data(
                papers=papers,
                session_context=session.context if session else {},
                format=export_format,
                session_id=session_id
            )
            
            return f"Data successfully exported to: {export_path}\n\nThe export includes:\n- Research papers metadata\n- Extracted data (if available)\n- Analysis results (if available)\n- Session summary"
            
        except Exception as e:
            logger.error(f"Error in data export: {e}")
            return f"I encountered an error during export: {str(e)}. Please try again."
    
    async def _handle_data_validation(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle data validation request."""
        try:
            # Get extraction data
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context.get("data_extractions"):
                return "No extracted data found for validation. Please perform data extraction first."
            
            extractions = [
                DataExtraction(**ext) for ext in session.context["data_extractions"]
            ]
            
            # Perform validation
            validation_results = await self._validate_extracted_data(extractions)
            
            # Update session context
            await self._update_session_context(session_id, {
                "validation_results": validation_results
            })
            
            return await self._generate_validation_summary(validation_results)
            
        except Exception as e:
            logger.error(f"Error in data validation: {e}")
            return f"I encountered an error during validation: {str(e)}. Please try again."
    
    async def _handle_meta_analysis(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle meta-analysis request."""
        try:
            # Get extraction data
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context.get("data_extractions"):
                return "No extracted data found for meta-analysis. Please perform data extraction first."
            
            extractions = [
                DataExtraction(**ext) for ext in session.context["data_extractions"]
            ]
            
            # Check if data is suitable for meta-analysis
            suitability = await self._assess_meta_analysis_suitability(extractions)
            
            if not suitability["suitable"]:
                return f"The extracted data is not suitable for meta-analysis: {suitability['reason']}"
            
            # Perform meta-analysis
            meta_results = await self._perform_meta_analysis(extractions, session_id)
            
            # Update session context
            await self._update_session_context(session_id, {
                "meta_analysis": meta_results
            })
            
            return await self._generate_meta_analysis_summary(meta_results)
            
        except Exception as e:
            logger.error(f"Error in meta-analysis: {e}")
            return f"I encountered an error during meta-analysis: {str(e)}. Please try again."
    
    async def _handle_visualization(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle visualization request."""
        try:
            # Get session data
            session = await self.chat_memory.load_session(session_id)
            
            if not session:
                return "No session data found for visualization."
            
            # Create visualizations based on available data
            visualizations = await self._create_data_visualizations(
                session_id, session.context
            )
            
            # Update session context
            await self._update_session_context(session_id, {
                "visualizations": visualizations
            })
            
            return await self._describe_visualizations(visualizations)
            
        except Exception as e:
            logger.error(f"Error creating visualizations: {e}")
            return f"I encountered an error creating visualizations: {str(e)}. Please try again."
    
    async def _handle_quality_assessment(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle quality assessment request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not papers:
                return "No papers found for quality assessment."
            
            # Perform quality assessment
            quality_results = await self._assess_study_quality(papers)
            
            await self._update_session_context(session_id, {
                "quality_assessment": quality_results
            })
            
            return await self._generate_quality_assessment_summary(quality_results)
            
        except Exception as e:
            logger.error(f"Error in quality assessment: {e}")
            return f"I encountered an error during quality assessment: {str(e)}. Please try again."
    
    async def _handle_bias_assessment(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle bias assessment request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not papers:
                return "No papers found for bias assessment."
            
            # Perform bias assessment
            bias_results = await self._assess_publication_bias(papers)
            
            await self._update_session_context(session_id, {
                "bias_assessment": bias_results
            })
            
            return await self._generate_bias_assessment_summary(bias_results)
            
        except Exception as e:
            logger.error(f"Error in bias assessment: {e}")
            return f"I encountered an error during bias assessment: {str(e)}. Please try again."
    
    async def _handle_forest_plot(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle forest plot generation request."""
        try:
            # Get meta-analysis data
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context.get("meta_analysis"):
                return "No meta-analysis data found. Please perform meta-analysis first."
            
            # Create forest plot data
            forest_plot_data = await self._create_forest_plot_data(
                session.context["meta_analysis"]
            )
            
            await self._update_session_context(session_id, {
                "forest_plot": forest_plot_data
            })
            
            return "Forest plot data created successfully. The plot shows individual study effects and the pooled effect size with confidence intervals."
            
        except Exception as e:
            logger.error(f"Error creating forest plot: {e}")
            return f"I encountered an error creating the forest plot: {str(e)}. Please try again."
    
    async def _handle_funnel_plot(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle funnel plot generation request."""
        try:
            # Get meta-analysis data
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context.get("meta_analysis"):
                return "No meta-analysis data found. Please perform meta-analysis first."
            
            # Create funnel plot data
            funnel_plot_data = await self._create_funnel_plot_data(
                session.context["meta_analysis"]
            )
            
            await self._update_session_context(session_id, {
                "funnel_plot": funnel_plot_data
            })
            
            return "Funnel plot data created successfully. The plot can help assess publication bias by showing the relationship between effect size and study precision."
            
        except Exception as e:
            logger.error(f"Error creating funnel plot: {e}")
            return f"I encountered an error creating the funnel plot: {str(e)}. Please try again."
    
    # Helper methods for data processing
    
    async def _determine_extraction_type(
        self,
        message: str,
        papers: List[PubMedResult]
    ) -> str:
        """Determine the appropriate extraction schema type."""
        # Analyze paper types and message content
        study_types = [paper.study_type for paper in papers if paper.study_type]
        study_type_counts = Counter(study_types)
        
        # Use LLM to determine best extraction type
        prompt = f"""Based on this request and study types, determine the best data extraction schema:

User request: {message}

Study types in papers: {dict(study_type_counts)}

Available schemas: clinical_trial, observational, systematic_review

Return just the schema name that best fits the data and request."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=50
        )
        
        schema_type = response.strip().lower()
        return schema_type if schema_type in self.extraction_schemas else "clinical_trial"
    
    async def _extract_data_from_papers(
        self,
        papers: List[PubMedResult],
        schema: List[DataExtractionField],
        session_id: str
    ) -> List[DataExtraction]:
        """Extract structured data from papers using the schema."""
        extractions = []
        
        # Process papers in batches to manage API limits
        batch_size = 5
        for i in range(0, len(papers), batch_size):
            batch = papers[i:i + batch_size]
            batch_tasks = []
            
            for paper in batch:
                if paper.abstract:  # Only process papers with abstracts
                    task = self._extract_single_paper_data(paper, schema, session_id)
                    batch_tasks.append(task)
            
            # Process batch concurrently
            if batch_tasks:
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                for result in batch_results:
                    if isinstance(result, DataExtraction):
                        extractions.append(result)
                    elif isinstance(result, Exception):
                        logger.warning(f"Extraction failed: {result}")
        
        return extractions
    
    async def _extract_single_paper_data(
        self,
        paper: PubMedResult,
        schema: List[DataExtractionField],
        session_id: str
    ) -> DataExtraction:
        """Extract data from a single paper."""
        try:
            # Use the Groq service's extraction method
            extracted_data = await self.groq_service.extract_data_from_abstract(
                abstract=paper.abstract or "",
                extraction_schema=[field.dict() for field in schema],
                title=paper.title
            )
            
            # Calculate confidence based on data completeness
            total_fields = len(schema)
            extracted_fields = len([k for k, v in extracted_data.items() if v is not None])
            confidence = extracted_fields / total_fields if total_fields > 0 else 0.0
            
            # Determine quality based on confidence and required fields
            required_fields = [f for f in schema if f.required]
            required_extracted = len([
                f.name for f in required_fields 
                if extracted_data.get(f.name) is not None
            ])
            
            if required_fields:
                quality_score = required_extracted / len(required_fields)
                if quality_score >= 0.8:
                    quality = "high"
                elif quality_score >= 0.6:
                    quality = "medium"
                else:
                    quality = "low"
            else:
                quality = "medium"
            
            extraction = DataExtraction(
                id=f"extraction_{session_id}_{paper.pmid}",
                pmid=paper.pmid,
                research_session_id=session_id,
                extracted_fields=extracted_data,
                extraction_schema=schema,
                confidence_score=confidence,
                extraction_quality=quality,
                extracted_by="data_processing_agent"
            )
            
            return extraction
            
        except Exception as e:
            logger.error(f"Error extracting data from paper {paper.pmid}: {e}")
            # Return empty extraction with error info
            return DataExtraction(
                id=f"extraction_{session_id}_{paper.pmid}_failed",
                pmid=paper.pmid,
                research_session_id=session_id,
                extracted_fields={},
                extraction_schema=schema,
                confidence_score=0.0,
                extraction_quality="low",
                reviewer_notes=f"Extraction failed: {str(e)}",
                extracted_by="data_processing_agent"
            )
    
    async def _perform_statistical_analysis(
        self,
        extractions: List[DataExtraction],
        session_id: str
    ) -> Dict[str, Any]:
        """Perform statistical analysis on extracted data."""
        analysis_results = {
            "sample_sizes": [],
            "effect_sizes": [],
            "p_values": [],
            "summary_stats": {},
            "heterogeneity": {},
            "recommendations": []
        }
        
        # Extract numerical data for analysis
        for extraction in extractions:
            data = extraction.extracted_fields
            
            # Collect sample sizes
            if "sample_size" in data and isinstance(data["sample_size"], (int, float)):
                analysis_results["sample_sizes"].append(data["sample_size"])
            
            # Collect effect sizes
            if "effect_size" in data and isinstance(data["effect_size"], (int, float)):
                analysis_results["effect_sizes"].append(data["effect_size"])
            
            # Collect p-values
            if "p_value" in data and isinstance(data["p_value"], (int, float)):
                analysis_results["p_values"].append(data["p_value"])
        
        # Calculate summary statistics
        if analysis_results["sample_sizes"]:
            sizes = analysis_results["sample_sizes"]
            analysis_results["summary_stats"]["sample_sizes"] = {
                "mean": float(np.mean(sizes)),
                "median": float(np.median(sizes)),
                "min": float(np.min(sizes)),
                "max": float(np.max(sizes)),
                "total": float(np.sum(sizes))
            }
        
        if analysis_results["effect_sizes"]:
            effects = analysis_results["effect_sizes"]
            analysis_results["summary_stats"]["effect_sizes"] = {
                "mean": float(np.mean(effects)),
                "median": float(np.median(effects)),
                "std": float(np.std(effects)),
                "min": float(np.min(effects)),
                "max": float(np.max(effects))
            }
            
            # Calculate heterogeneity (simplified I²)
            if len(effects) > 1:
                variance = np.var(effects)
                analysis_results["heterogeneity"]["i_squared"] = min(100, variance * 10)  # Simplified calculation
        
        if analysis_results["p_values"]:
            p_vals = [p for p in analysis_results["p_values"] if p <= 1.0]  # Valid p-values
            if p_vals:
                significant_count = len([p for p in p_vals if p < 0.05])
                analysis_results["summary_stats"]["significance"] = {
                    "total_tests": len(p_vals),
                    "significant": significant_count,
                    "percentage_significant": (significant_count / len(p_vals)) * 100
                }
        
        # Generate recommendations
        analysis_results["recommendations"] = await self._generate_analysis_recommendations(
            analysis_results
        )
        
        return analysis_results
    
    async def _generate_analysis_recommendations(
        self, analysis_results: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on statistical analysis."""
        recommendations = []
        
        # Sample size recommendations
        if analysis_results.get("summary_stats", {}).get("sample_sizes"):
            sizes = analysis_results["summary_stats"]["sample_sizes"]
            if sizes["mean"] < 100:
                recommendations.append("Consider including larger studies to improve statistical power")
            if sizes["max"] / sizes["min"] > 10:
                recommendations.append("High variability in sample sizes may affect meta-analysis validity")
        
        # Effect size recommendations
        if analysis_results.get("summary_stats", {}).get("effect_sizes"):
            effects = analysis_results["summary_stats"]["effect_sizes"]
            if abs(effects["mean"]) < 0.2:
                recommendations.append("Small effect sizes detected - consider clinical significance")
            if effects["std"] > abs(effects["mean"]):
                recommendations.append("High variability in effect sizes - investigate sources of heterogeneity")
        
        # Heterogeneity recommendations
        if analysis_results.get("heterogeneity", {}).get("i_squared", 0) > 50:
            recommendations.append("High heterogeneity detected - consider subgroup analysis or random effects model")
        
        # Significance recommendations
        if analysis_results.get("summary_stats", {}).get("significance"):
            sig = analysis_results["summary_stats"]["significance"]
            if sig["percentage_significant"] < 50:
                recommendations.append("Low percentage of significant results - consider publication bias assessment")
        
        return recommendations
    
    async def _determine_export_format(self, message: str) -> str:
        """Determine export format from user message."""
        formats = {
            "csv": ["csv", "excel", "spreadsheet"],
            "json": ["json", "api", "structured"],
            "pdf": ["pdf", "report", "document"],
            "html": ["html", "web", "browser"]
        }
        
        message_lower = message.lower()
        
        for format_type, keywords in formats.items():
            if any(keyword in message_lower for keyword in keywords):
                return format_type
        
        return "csv"  # Default format
    
    async def _export_data(
        self,
        papers: List[PubMedResult],
        session_context: Dict[str, Any],
        format: str,
        session_id: str
    ) -> str:
        """Export data in the specified format."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        export_dir = settings.exports_dir
        export_dir.mkdir(exist_ok=True)
        
        if format == "csv":
            return await self._export_csv(papers, session_context, export_dir, timestamp, session_id)
        elif format == "json":
            return await self._export_json(papers, session_context, export_dir, timestamp, session_id)
        elif format == "pdf":
            return await self._export_pdf(papers, session_context, export_dir, timestamp, session_id)
        else:
            return await self._export_csv(papers, session_context, export_dir, timestamp, session_id)
    
    async def _export_csv(
        self,
        papers: List[PubMedResult],
        session_context: Dict[str, Any],
        export_dir: Path,
        timestamp: str,
        session_id: str
    ) -> str:
        """Export data as CSV files."""
        # Export papers data
        papers_data = []
        for paper in papers:
            papers_data.append({
                "PMID": paper.pmid,
                "Title": paper.title,
                "Journal": paper.journal,
                "Publication_Date": paper.publication_date,
                "Authors": "; ".join(paper.authors),
                "Abstract": paper.abstract,
                "DOI": paper.doi,
                "Keywords": "; ".join(paper.keywords) if paper.keywords else "",
                "MeSH_Terms": "; ".join(paper.mesh_terms) if paper.mesh_terms else "",
                "Study_Type": paper.study_type,
                "Relevance_Score": paper.relevance_score,
                "Inclusion_Decision": paper.inclusion_decision
            })
        
        papers_df = pd.DataFrame(papers_data)
        papers_file = export_dir / f"papers_{session_id}_{timestamp}.csv"
        papers_df.to_csv(papers_file, index=False)
        
        export_files = [str(papers_file)]
        
        # Export extracted data if available
        if session_context.get("data_extractions"):
            extracted_data = []
            for extraction_dict in session_context["data_extractions"]:
                extraction = DataExtraction(**extraction_dict)
                row = {
                    "PMID": extraction.pmid,
                    "Confidence_Score": extraction.confidence_score,
                    "Quality": extraction.extraction_quality,
                }
                # Add extracted fields
                row.update(extraction.extracted_fields)
                extracted_data.append(row)
            
            extracted_df = pd.DataFrame(extracted_data)
            extracted_file = export_dir / f"extracted_data_{session_id}_{timestamp}.csv"
            extracted_df.to_csv(extracted_file, index=False)
            export_files.append(str(extracted_file))
        
        # Export statistical analysis if available
        if session_context.get("statistical_analysis"):
            stats = session_context["statistical_analysis"]
            stats_data = []
            
            if stats.get("summary_stats"):
                for category, values in stats["summary_stats"].items():
                    if isinstance(values, dict):
                        for metric, value in values.items():
                            stats_data.append({
                                "Category": category,
                                "Metric": metric,
                                "Value": value
                            })
            
            if stats_data:
                stats_df = pd.DataFrame(stats_data)
                stats_file = export_dir / f"statistics_{session_id}_{timestamp}.csv"
                stats_df.to_csv(stats_file, index=False)
                export_files.append(str(stats_file))
        
        return f"CSV export completed: {len(export_files)} files created in {export_dir}"
    
    async def _export_json(
        self,
        papers: List[PubMedResult],
        session_context: Dict[str, Any],
        export_dir: Path,
        timestamp: str,
        session_id: str
    ) -> str:
        """Export data as JSON file."""
        export_data = {
            "session_id": session_id,
            "export_timestamp": datetime.now().isoformat(),
            "papers": [paper.dict() for paper in papers],
            "analysis_results": session_context
        }
        
        export_file = export_dir / f"research_data_{session_id}_{timestamp}.json"
        
        with open(export_file, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        return str(export_file)
    
    async def _export_pdf(
        self,
        papers: List[PubMedResult],
        session_context: Dict[str, Any],
        export_dir: Path,
        timestamp: str,
        session_id: str
    ) -> str:
        """Export data as PDF report."""
        # For now, create a text summary that could be converted to PDF
        # In a full implementation, you'd use libraries like reportlab or weasyprint
        
        report_content = await self._generate_comprehensive_summary(
            {
                "total_papers": len(papers),
                "extractions": session_context.get("data_extractions", []),
                "analysis": session_context.get("statistical_analysis", {}),
                "research_requirements": session_context.get("research_requirements", {})
            },
            session_id
        )
        
        report_file = export_dir / f"research_report_{session_id}_{timestamp}.txt"
        
        with open(report_file, 'w') as f:
            f.write(report_content)
        
        return str(report_file)
    
    async def _validate_extracted_data(
        self, extractions: List[DataExtraction]
    ) -> Dict[str, Any]:
        """Validate extracted data for quality and consistency."""
        validation_results = {
            "total_extractions": len(extractions),
            "quality_distribution": {"high": 0, "medium": 0, "low": 0},
            "confidence_stats": {},
            "completeness_stats": {},
            "consistency_issues": [],
            "recommendations": []
        }
        
        # Analyze quality distribution
        for extraction in extractions:
            quality = extraction.extraction_quality or "low"
            validation_results["quality_distribution"][quality] += 1
        
        # Analyze confidence scores
        confidence_scores = [
            e.confidence_score for e in extractions 
            if e.confidence_score is not None
        ]
        
        if confidence_scores:
            validation_results["confidence_stats"] = {
                "mean": float(np.mean(confidence_scores)),
                "median": float(np.median(confidence_scores)),
                "min": float(np.min(confidence_scores)),
                "max": float(np.max(confidence_scores)),
                "std": float(np.std(confidence_scores))
            }
        
        # Check completeness
        if extractions:
            schema_length = len(extractions[0].extraction_schema)
            completeness_scores = []
            
            for extraction in extractions:
                filled_fields = len([
                    v for v in extraction.extracted_fields.values() 
                    if v is not None and v != ""
                ])
                completeness = filled_fields / schema_length if schema_length > 0 else 0
                completeness_scores.append(completeness)
            
            validation_results["completeness_stats"] = {
                "mean": float(np.mean(completeness_scores)),
                "min": float(np.min(completeness_scores)),
                "max": float(np.max(completeness_scores))
            }
        
        # Generate recommendations
        validation_results["recommendations"] = await self._generate_validation_recommendations(
            validation_results
        )
        
        return validation_results
    
    async def _generate_validation_recommendations(
        self, validation_results: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []
        
        # Quality recommendations
        quality_dist = validation_results.get("quality_distribution", {})
        total = quality_dist.get("high", 0) + quality_dist.get("medium", 0) + quality_dist.get("low", 0)
        
        if total > 0:
            low_quality_pct = (quality_dist.get("low", 0) / total) * 100
            if low_quality_pct > 30:
                recommendations.append("High percentage of low-quality extractions - consider manual review")
        
        # Confidence recommendations
        conf_stats = validation_results.get("confidence_stats", {})
        if conf_stats.get("mean", 0) < 0.7:
            recommendations.append("Low average confidence scores - consider improving extraction prompts or manual validation")
        
        # Completeness recommendations
        comp_stats = validation_results.get("completeness_stats", {})
        if comp_stats.get("mean", 0) < 0.6:
            recommendations.append("Low data completeness - many required fields are missing")
        
        return recommendations
    
    async def _assess_meta_analysis_suitability(
        self, extractions: List[DataExtraction]
    ) -> Dict[str, Any]:
        """Assess whether extracted data is suitable for meta-analysis."""
        if len(extractions) < 2:
            return {
                "suitable": False,
                "reason": "Need at least 2 studies for meta-analysis"
            }
        
        # Check for required statistical measures
        effect_sizes = []
        sample_sizes = []
        
        for extraction in extractions:
            data = extraction.extracted_fields
            
            if "effect_size" in data and isinstance(data["effect_size"], (int, float)):
                effect_sizes.append(data["effect_size"])
            
            if "sample_size" in data and isinstance(data["sample_size"], (int, float)):
                sample_sizes.append(data["sample_size"])
        
        if len(effect_sizes) < 2:
            return {
                "suitable": False,
                "reason": "Insufficient effect size data for meta-analysis"
            }
        
        if len(sample_sizes) < 2:
            return {
                "suitable": False,
                "reason": "Insufficient sample size data for meta-analysis"
            }
        
        return {
            "suitable": True,
            "reason": "Data appears suitable for meta-analysis",
            "studies_with_effect_sizes": len(effect_sizes),
            "studies_with_sample_sizes": len(sample_sizes)
        }
    
    async def _perform_meta_analysis(
        self,
        extractions: List[DataExtraction],
        session_id: str
    ) -> Dict[str, Any]:
        """Perform meta-analysis on extracted data."""
        # Extract relevant data
        studies = []
        for extraction in extractions:
            data = extraction.extracted_fields
            
            study_data = {
                "pmid": extraction.pmid,
                "effect_size": data.get("effect_size"),
                "sample_size": data.get("sample_size"),
                "p_value": data.get("p_value"),
                "confidence_interval": data.get("confidence_interval")
            }
            
            # Only include studies with required data
            if study_data["effect_size"] is not None and study_data["sample_size"] is not None:
                studies.append(study_data)
        
        if len(studies) < 2:
            return {"error": "Insufficient data for meta-analysis"}
        
        # Calculate weights (inverse variance weighting - simplified)
        effect_sizes = np.array([s["effect_size"] for s in studies])
        sample_sizes = np.array([s["sample_size"] for s in studies])
        
        # Simple inverse variance weights (assuming standard errors proportional to 1/sqrt(n))
        weights = sample_sizes / np.sum(sample_sizes)
        
        # Calculate pooled effect size
        pooled_effect = np.sum(effect_sizes * weights)
        
        # Calculate heterogeneity (simplified I²)
        weighted_mean_diff = (effect_sizes - pooled_effect) ** 2
        q_statistic = np.sum(weights * weighted_mean_diff)
        i_squared = max(0, ((q_statistic - (len(studies) - 1)) / q_statistic) * 100)
        
        # Calculate pooled standard error (simplified)
        pooled_se = np.sqrt(1 / np.sum(weights * sample_sizes))
        
        # 95% confidence interval
        ci_lower = pooled_effect - 1.96 * pooled_se
        ci_upper = pooled_effect + 1.96 * pooled_se
        
        meta_results = {
            "pooled_effect_size": float(pooled_effect),
            "confidence_interval": [float(ci_lower), float(ci_upper)],
            "heterogeneity_i_squared": float(i_squared),
            "q_statistic": float(q_statistic),
            "number_of_studies": len(studies),
            "total_participants": int(np.sum(sample_sizes)),
            "individual_studies": studies,
            "interpretation": await self._interpret_meta_analysis(
                pooled_effect, i_squared, len(studies)
            )
        }
        
        return meta_results
    
    async def _interpret_meta_analysis(
        self, pooled_effect: float, i_squared: float, n_studies: int
    ) -> str:
        """Generate interpretation of meta-analysis results."""
        interpretation_parts = []
        
        # Effect size interpretation
        abs_effect = abs(pooled_effect)
        if abs_effect < 0.2:
            interpretation_parts.append("small effect size")
        elif abs_effect < 0.5:
            interpretation_parts.append("medium effect size")
        elif abs_effect < 0.8:
            interpretation_parts.append("large effect size")
        else:
            interpretation_parts.append("very large effect size")
        
        # Heterogeneity interpretation
        if i_squared < 25:
            interpretation_parts.append("low heterogeneity")
        elif i_squared < 50:
            interpretation_parts.append("moderate heterogeneity")
        elif i_squared < 75:
            interpretation_parts.append("substantial heterogeneity")
        else:
            interpretation_parts.append("considerable heterogeneity")
        
        # Sample size interpretation
        if n_studies < 5:
            interpretation_parts.append("limited number of studies")
        elif n_studies < 10:
            interpretation_parts.append("moderate number of studies")
        else:
            interpretation_parts.append("substantial number of studies")
        
        return f"The meta-analysis shows a {', '.join(interpretation_parts)}."
    
    async def _assess_study_quality(
        self, papers: List[PubMedResult]
    ) -> Dict[str, Any]:
        """Assess quality of studies using automated criteria."""
        quality_results = {
            "overall_quality": {"high": 0, "medium": 0, "low": 0},
            "criteria_scores": {},
            "individual_assessments": []
        }
        
        for paper in papers:
            # Assess individual paper quality
            quality_score = await self._assess_individual_study_quality(paper)
            
            quality_level = "high" if quality_score >= 0.7 else "medium" if quality_score >= 0.4 else "low"
            quality_results["overall_quality"][quality_level] += 1
            
            quality_results["individual_assessments"].append({
                "pmid": paper.pmid,
                "title": paper.title,
                "quality_score": quality_score,
                "quality_level": quality_level
            })
        
        return quality_results
    
    async def _assess_individual_study_quality(self, paper: PubMedResult) -> float:
        """Assess quality of an individual study."""
        quality_factors = {
            "has_abstract": 1.0 if paper.abstract else 0.0,
            "recent_publication": 1.0 if self._is_recent_publication(paper.publication_date) else 0.5,
            "has_doi": 1.0 if paper.doi else 0.5,
            "has_mesh_terms": 1.0 if paper.mesh_terms else 0.5,
            "journal_quality": await self._assess_journal_quality(paper.journal)
        }
        
        # Weight factors
        weights = {
            "has_abstract": 0.3,
            "recent_publication": 0.2,
            "has_doi": 0.1,
            "has_mesh_terms": 0.1,
            "journal_quality": 0.3
        }
        
        weighted_score = sum(
            quality_factors[factor] * weights[factor]
            for factor in quality_factors
        )
        
        return weighted_score
    
    def _is_recent_publication(self, pub_date: Optional[str]) -> bool:
        """Check if publication is recent (within last 10 years)."""
        if not pub_date:
            return False
        
        try:
            year = int(pub_date.split()[-1])
            current_year = datetime.now().year
            return (current_year - year) <= 10
        except (ValueError, IndexError):
            return False
    
    async def _assess_journal_quality(self, journal: str) -> float:
        """Assess journal quality (simplified assessment)."""
        if not journal:
            return 0.5
        
        # In a real implementation, this would check against journal impact factors
        # or journal quality databases. For now, use simple heuristics.
        
        high_quality_indicators = [
            "nature", "science", "cell", "nejm", "lancet", "jama", "bmj",
            "plos one", "cochrane", "systematic review"
        ]
        
        journal_lower = journal.lower()
        
        for indicator in high_quality_indicators:
            if indicator in journal_lower:
                return 0.9
        
        # Check for review journals
        if "review" in journal_lower:
            return 0.8
        
        return 0.6  # Default score
    
    async def _assess_publication_bias(
        self, papers: List[PubMedResult]
    ) -> Dict[str, Any]:
        """Assess potential publication bias in the paper set."""
        bias_results = {
            "total_papers": len(papers),
            "bias_indicators": {},
            "risk_level": "low",
            "recommendations": []
        }
        
        # Check for small study effects
        sample_sizes = []
        for paper in papers:
            if hasattr(paper, 'sample_size') and paper.sample_size:
                sample_sizes.append(paper.sample_size)
        
        if sample_sizes:
            mean_sample_size = np.mean(sample_sizes)
            small_studies = len([s for s in sample_sizes if s < mean_sample_size * 0.5])
            bias_results["bias_indicators"]["small_study_percentage"] = (small_studies / len(sample_sizes)) * 100
        
        # Check language bias
        languages = [getattr(paper, 'language', 'english') for paper in papers]
        english_papers = len([l for l in languages if l.lower() == 'english'])
        bias_results["bias_indicators"]["english_language_percentage"] = (english_papers / len(papers)) * 100
        
        # Check temporal distribution
        years = []
        for paper in papers:
            if paper.publication_date:
                try:
                    year = int(paper.publication_date.split()[-1])
                    years.append(year)
                except (ValueError, IndexError):
                    continue
        
        if years:
            recent_papers = len([y for y in years if datetime.now().year - y <= 5])
            bias_results["bias_indicators"]["recent_papers_percentage"] = (recent_papers / len(years)) * 100
        
        # Assess overall bias risk
        bias_results["risk_level"] = await self._determine_bias_risk_level(bias_results["bias_indicators"])
        bias_results["recommendations"] = await self._generate_bias_recommendations(bias_results)
        
        return bias_results
    
    async def _determine_bias_risk_level(self, indicators: Dict[str, float]) -> str:
        """Determine overall bias risk level."""
        risk_factors = 0
        
        # Small study bias
        if indicators.get("small_study_percentage", 0) > 50:
            risk_factors += 1
        
        # Language bias
        if indicators.get("english_language_percentage", 0) > 90:
            risk_factors += 1
        
        # Recency bias
        if indicators.get("recent_papers_percentage", 0) > 80:
            risk_factors += 1
        
        if risk_factors >= 2:
            return "high"
        elif risk_factors == 1:
            return "moderate"
        else:
            return "low"
    
    async def _generate_bias_recommendations(
        self, bias_results: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations for addressing publication bias."""
        recommendations = []
        indicators = bias_results.get("bias_indicators", {})
        
        if indicators.get("small_study_percentage", 0) > 50:
            recommendations.append("High proportion of small studies detected - consider funnel plot analysis")
        
        if indicators.get("english_language_percentage", 0) > 90:
            recommendations.append("Search may be biased toward English-language publications - consider multilingual searches")
        
        if indicators.get("recent_papers_percentage", 0) > 80:
            recommendations.append("Most papers are recent - consider if older relevant studies are missing")
        
        if not recommendations:
            recommendations.append("No major publication bias indicators detected")
        
        return recommendations
    
    async def _create_forest_plot_data(self, meta_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create data structure for forest plot visualization."""
        studies = meta_analysis.get("individual_studies", [])
        
        forest_data = {
            "type": "forest_plot",
            "studies": [],
            "pooled_effect": meta_analysis.get("pooled_effect_size"),
            "pooled_ci": meta_analysis.get("confidence_interval"),
            "heterogeneity": meta_analysis.get("heterogeneity_i_squared")
        }
        
        for study in studies:
            # In a real implementation, you'd calculate individual CIs
            forest_data["studies"].append({
                "pmid": study["pmid"],
                "effect_size": study["effect_size"],
                "sample_size": study["sample_size"],
                "weight": study["sample_size"] / meta_analysis.get("total_participants", 1)
            })
        
        return forest_data
    
    async def _create_funnel_plot_data(self, meta_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create data structure for funnel plot visualization."""
        studies = meta_analysis.get("individual_studies", [])
        
        funnel_data = {
            "type": "funnel_plot",
            "studies": [],
            "pooled_effect": meta_analysis.get("pooled_effect_size")
        }
        
        for study in studies:
            # Calculate standard error (simplified)
            se = 1 / np.sqrt(study["sample_size"]) if study["sample_size"] > 0 else 0.1
            
            funnel_data["studies"].append({
                "pmid": study["pmid"],
                "effect_size": study["effect_size"],
                "standard_error": se,
                "sample_size": study["sample_size"]
            })
        
        return funnel_data
    
    async def _create_data_visualizations(
        self,
        session_id: str,
        session_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create various data visualizations based on session data."""
        visualizations = {}
        
        # Sample size distribution
        if session_context.get("data_extractions"):
            sample_sizes = []
            for ext_dict in session_context["data_extractions"]:
                ext = DataExtraction(**ext_dict)
                if "sample_size" in ext.extracted_fields:
                    try:
                        size = float(ext.extracted_fields["sample_size"])
                        sample_sizes.append(size)
                    except (ValueError, TypeError):
                        continue
            
            if sample_sizes:
                visualizations["sample_size_distribution"] = {
                    "type": "histogram",
                    "data": sample_sizes,
                    "title": "Sample Size Distribution",
                    "x_label": "Sample Size",
                    "y_label": "Frequency"
                }
        
        # Effect size forest plot (if meta-analysis available)
        if session_context.get("meta_analysis"):
            visualizations["forest_plot"] = session_context.get("forest_plot", {})
        
        # Quality distribution pie chart
        if session_context.get("quality_assessment"):
            quality_dist = session_context["quality_assessment"].get("overall_quality", {})
            visualizations["quality_distribution"] = {
                "type": "pie_chart",
                "data": quality_dist,
                "title": "Study Quality Distribution"
            }
        
        return visualizations
    
    async def _describe_visualizations(self, visualizations: Dict[str, Any]) -> str:
        """Describe available visualizations."""
        if not visualizations:
            return "No visualizations could be created with the current data."
        
        descriptions = ["## Data Visualizations Created\n"]
        
        for viz_name, viz_data in visualizations.items():
            viz_type = viz_data.get("type", "unknown")
            title = viz_data.get("title", viz_name.replace("_", " ").title())
            
            descriptions.append(f"### {title}")
            descriptions.append(f"- Type: {viz_type}")
            
            if viz_type == "histogram" and "data" in viz_data:
                descriptions.append(f"- Data points: {len(viz_data['data'])}")
                descriptions.append(f"- Range: {min(viz_data['data']):.2f} - {max(viz_data['data']):.2f}")
            elif viz_type == "pie_chart" and "data" in viz_data:
                total = sum(viz_data['data'].values())
                descriptions.append(f"- Categories: {len(viz_data['data'])}")
                descriptions.append(f"- Total items: {total}")
            elif viz_type == "forest_plot":
                descriptions.append(f"- Studies: {len(viz_data.get('studies', []))}")
                descriptions.append(f"- Pooled effect: {viz_data.get('pooled_effect', 'N/A')}")
            
            descriptions.append("")
        
        descriptions.append("*Note: In the full UI, these would be interactive charts and graphs.*")
        
        return "\n".join(descriptions)
    
    # Summary generation methods
    
    async def _generate_comprehensive_summary(
        self,
        summary_data: Dict[str, Any],
        session_id: str
    ) -> str:
        """Generate a comprehensive summary of all analysis."""
        summary_parts = [
            "# Comprehensive Research Analysis Report",
            f"**Session ID:** {session_id}",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## Overview"
        ]
        
        # Research question and requirements
        requirements = summary_data.get("research_requirements", {})
        if requirements:
            summary_parts.extend([
                f"**Research Question:** {requirements.get('research_question', 'Not specified')}",
                f"**Population:** {requirements.get('population', 'Not specified')}",
                f"**Intervention:** {requirements.get('intervention', 'Not specified')}",
                f"**Comparison:** {requirements.get('comparison', 'Not specified')}",
                f"**Outcome:** {requirements.get('outcome', 'Not specified')}",
                ""
            ])
        
        # Papers summary
        total_papers = summary_data.get("total_papers", 0)
        summary_parts.extend([
            f"**Total Papers:** {total_papers}",
            ""
        ])
        
        # Data extraction summary
        extractions = summary_data.get("extractions", [])
        if extractions:
            high_quality = len([e for e in extractions if e.get("extraction_quality") == "high"])
            medium_quality = len([e for e in extractions if e.get("extraction_quality") == "medium"])
            low_quality = len([e for e in extractions if e.get("extraction_quality") == "low"])
            
            summary_parts.extend([
                "## Data Extraction Results",
                f"**Papers with extracted data:** {len(extractions)}",
                f"**Quality distribution:**",
                f"- High quality: {high_quality} ({high_quality/len(extractions)*100:.1f}%)",
                f"- Medium quality: {medium_quality} ({medium_quality/len(extractions)*100:.1f}%)",
                f"- Low quality: {low_quality} ({low_quality/len(extractions)*100:.1f}%)",
                ""
            ])
        
        # Statistical analysis summary
        analysis = summary_data.get("analysis", {})
        if analysis:
            summary_parts.append("## Statistical Analysis")
            
            if analysis.get("summary_stats"):
                stats = analysis["summary_stats"]
                
                if "sample_sizes" in stats:
                    ss = stats["sample_sizes"]
                    summary_parts.extend([
                        f"**Sample Sizes:**",
                        f"- Total participants: {ss.get('total', 0):.0f}",
                        f"- Mean per study: {ss.get('mean', 0):.1f}",
                        f"- Range: {ss.get('min', 0):.0f} - {ss.get('max', 0):.0f}",
                        ""
                    ])
                
                if "effect_sizes" in stats:
                    es = stats["effect_sizes"]
                    summary_parts.extend([
                        f"**Effect Sizes:**",
                        f"- Mean effect: {es.get('mean', 0):.3f}",
                        f"- Standard deviation: {es.get('std', 0):.3f}",
                        f"- Range: {es.get('min', 0):.3f} - {es.get('max', 0):.3f}",
                        ""
                    ])
            
            if analysis.get("recommendations"):
                summary_parts.append("**Statistical Recommendations:**")
                for rec in analysis["recommendations"]:
                    summary_parts.append(f"- {rec}")
                summary_parts.append("")
        
        # Generate insights using LLM
        if summary_data:
            insights = await self._generate_summary_insights(summary_data)
            if insights:
                summary_parts.extend([
                    "## Key Insights",
                    insights,
                    ""
                ])
        
        summary_parts.extend([
            "## Conclusion",
            await self._generate_conclusion(summary_data),
            "",
            "---",
            f"*Report generated by Biomedical Landscape Analyzer - Data Processing Agent*"
        ])
        
        return "\n".join(summary_parts)
    
    async def _generate_summary_insights(self, summary_data: Dict[str, Any]) -> str:
        """Generate insights for the comprehensive summary."""
        prompt = f"""Based on this research analysis data, provide key insights:

Summary Data: {json.dumps(summary_data, indent=2, default=str)}

Generate 3-5 key insights about:
1. The quality and quantity of evidence
2. Patterns in the research findings
3. Strengths and limitations of the evidence base
4. Implications for clinical practice or research
5. Recommendations for future research

Keep insights concise and evidence-based."""
        
        insights = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800
        )
        
        return insights
    
    async def _generate_conclusion(self, summary_data: Dict[str, Any]) -> str:
        """Generate conclusion for the comprehensive summary."""
        total_papers = summary_data.get("total_papers", 0)
        extractions = summary_data.get("extractions", [])
        
        if total_papers == 0:
            return "No papers were analyzed in this research session."
        
        if not extractions:
            return f"This analysis reviewed {total_papers} papers but did not perform detailed data extraction. Consider extracting structured data for more comprehensive analysis."
        
        quality_counts = {}
        for ext in extractions:
            quality = ext.get("extraction_quality", "unknown")
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
        
        high_quality_count = quality_counts.get("high", 0)
        extraction_rate = len(extractions) / total_papers if total_papers > 0 else 0
        
        conclusion_parts = [
            f"This systematic analysis reviewed {total_papers} papers with data extraction performed on {len(extractions)} studies ({extraction_rate:.1%})."
        ]
        
        if high_quality_count > 0:
            conclusion_parts.append(f"The analysis identified {high_quality_count} high-quality studies suitable for evidence synthesis.")
        
        if summary_data.get("analysis", {}).get("recommendations"):
            conclusion_parts.append("Statistical analysis revealed important patterns that should inform future research and clinical practice.")
        
        return " ".join(conclusion_parts)
    
    # Response generation methods
    
    async def _generate_extraction_summary(
        self,
        extractions: List[DataExtraction],
        extraction_type: str,
        total_papers: int
    ) -> str:
        """Generate summary of data extraction results."""
        if not extractions:
            return f"Data extraction completed, but no structured data could be extracted from {total_papers} papers. This may be due to insufficient abstracts or incompatible study types."
        
        # Analyze extraction quality
        quality_counts = {"high": 0, "medium": 0, "low": 0}
        confidence_scores = []
        
        for extraction in extractions:
            quality = extraction.extraction_quality or "low"
            quality_counts[quality] += 1
            
            if extraction.confidence_score is not None:
                confidence_scores.append(extraction.confidence_score)
        
        avg_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
        
        summary_parts = [
            f"## Data Extraction Results",
            f"**Extraction type:** {extraction_type}",
            f"**Papers processed:** {total_papers}",
            f"**Successful extractions:** {len(extractions)} ({len(extractions)/total_papers:.1%})",
            f"**Average confidence:** {avg_confidence:.2f}",
            "",
            "### Quality Distribution:",
            f"- High quality: {quality_counts['high']} ({quality_counts['high']/len(extractions):.1%})",
            f"- Medium quality: {quality_counts['medium']} ({quality_counts['medium']/len(extractions):.1%})",
            f"- Low quality: {quality_counts['low']} ({quality_counts['low']/len(extractions):.1%})",
            ""
        ]
        
        # Show sample of extracted fields
        if extractions:
            sample_extraction = extractions[0]
            summary_parts.append("### Sample Extracted Fields:")
            for field_name, value in list(sample_extraction.extracted_fields.items())[:5]:
                if value is not None and str(value).strip():
                    summary_parts.append(f"- **{field_name}:** {str(value)[:100]}...")
            
            summary_parts.append("")
        
        summary_parts.extend([
            "### Next Steps:",
            "- Run statistical analysis on extracted data",
            "- Validate extraction quality if needed",
            "- Consider meta-analysis if appropriate",
            "- Export data for further analysis"
        ])
        
        return "\n".join(summary_parts)
    
    async def _generate_statistical_summary(self, analysis_results: Dict[str, Any]) -> str:
        """Generate summary of statistical analysis results."""
        summary_parts = [
            "## Statistical Analysis Results\n"
        ]
        
        # Sample size analysis
        if analysis_results.get("summary_stats", {}).get("sample_sizes"):
            ss = analysis_results["summary_stats"]["sample_sizes"]
            summary_parts.extend([
                "### Sample Size Analysis:",
                f"- **Total participants:** {ss['total']:.0f}",
                f"- **Mean per study:** {ss['mean']:.1f}",
                f"- **Median per study:** {ss['median']:.1f}",
                f"- **Range:** {ss['min']:.0f} - {ss['max']:.0f}",
                ""
            ])
        
        # Effect size analysis
        if analysis_results.get("summary_stats", {}).get("effect_sizes"):
            es = analysis_results["summary_stats"]["effect_sizes"]
            summary_parts.extend([
                "### Effect Size Analysis:",
                f"- **Mean effect:** {es['mean']:.3f}",
                f"- **Standard deviation:** {es['std']:.3f}",
                f"- **Range:** {es['min']:.3f} - {es['max']:.3f}",
                ""
            ])
        
        # Significance analysis
        if analysis_results.get("summary_stats", {}).get("significance"):
            sig = analysis_results["summary_stats"]["significance"]
            summary_parts.extend([
                "### Statistical Significance:",
                f"- **Tests analyzed:** {sig['total_tests']}",
                f"- **Significant results:** {sig['significant']} ({sig['percentage_significant']:.1f}%)",
                ""
            ])
        
        # Heterogeneity
        if analysis_results.get("heterogeneity", {}).get("i_squared"):
            i2 = analysis_results["heterogeneity"]["i_squared"]
            het_level = "Low" if i2 < 25 else "Moderate" if i2 < 50 else "Substantial" if i2 < 75 else "Considerable"
            summary_parts.extend([
                "### Heterogeneity Assessment:",
                f"- **I² statistic:** {i2:.1f}%",
                f"- **Interpretation:** {het_level} heterogeneity",
                ""
            ])
        
        # Recommendations
        if analysis_results.get("recommendations"):
            summary_parts.append("### Recommendations:")
            for rec in analysis_results["recommendations"]:
                summary_parts.append(f"- {rec}")
            summary_parts.append("")
        
        return "\n".join(summary_parts)
    
    async def _generate_validation_summary(self, validation_results: Dict[str, Any]) -> str:
        """Generate summary of data validation results."""
        summary_parts = [
            "## Data Validation Results\n",
            f"**Total extractions validated:** {validation_results.get('total_extractions', 0)}\n"
        ]
        
        # Quality distribution
        quality_dist = validation_results.get("quality_distribution", {})
        if quality_dist:
            total = sum(quality_dist.values())
            summary_parts.extend([
                "### Quality Distribution:",
                f"- High quality: {quality_dist.get('high', 0)} ({quality_dist.get('high', 0)/total:.1%})",
                f"- Medium quality: {quality_dist.get('medium', 0)} ({quality_dist.get('medium', 0)/total:.1%})",
                f"- Low quality: {quality_dist.get('low', 0)} ({quality_dist.get('low', 0)/total:.1%})",
                ""
            ])
        
        # Confidence statistics
        conf_stats = validation_results.get("confidence_stats", {})
        if conf_stats:
            summary_parts.extend([
                "### Confidence Statistics:",
                f"- Mean confidence: {conf_stats.get('mean', 0):.2f}",
                f"- Range: {conf_stats.get('min', 0):.2f} - {conf_stats.get('max', 0):.2f}",
                f"- Standard deviation: {conf_stats.get('std', 0):.2f}",
                ""
            ])
        
        # Completeness statistics
        comp_stats = validation_results.get("completeness_stats", {})
        if comp_stats:
            summary_parts.extend([
                "### Data Completeness:",
                f"- Mean completeness: {comp_stats.get('mean', 0):.2f}",
                f"- Range: {comp_stats.get('min', 0):.2f} - {comp_stats.get('max', 0):.2f}",
                ""
            ])
        
        # Recommendations
        recommendations = validation_results.get("recommendations", [])
        if recommendations:
            summary_parts.append("### Recommendations:")
            for rec in recommendations:
                summary_parts.append(f"- {rec}")
        
        return "\n".join(summary_parts)
    
    async def _generate_meta_analysis_summary(self, meta_results: Dict[str, Any]) -> str:
        """Generate summary of meta-analysis results."""
        if meta_results.get("error"):
            return f"Meta-analysis could not be completed: {meta_results['error']}"
        
        pooled_effect = meta_results.get("pooled_effect_size", 0)
        ci = meta_results.get("confidence_interval", [0, 0])
        i_squared = meta_results.get("heterogeneity_i_squared", 0)
        n_studies = meta_results.get("number_of_studies", 0)
        total_n = meta_results.get("total_participants", 0)
        
        summary_parts = [
            "## Meta-Analysis Results\n",
            f"**Number of studies:** {n_studies}",
            f"**Total participants:** {total_n}",
            "",
            "### Pooled Effect Size:",
            f"- **Effect size:** {pooled_effect:.3f}",
            f"- **95% Confidence interval:** [{ci[0]:.3f}, {ci[1]:.3f}]",
            "",
            "### Heterogeneity:",
            f"- **I² statistic:** {i_squared:.1f}%",
            f"- **Interpretation:** {meta_results.get('interpretation', 'Not available')}",
            ""
        ]
        
        # Statistical significance
        if ci[0] > 0 or ci[1] < 0:  # CI doesn't include 0
            summary_parts.append("- **Statistical significance:** Significant (95% CI does not include 0)")
        else:
            summary_parts.append("- **Statistical significance:** Not significant (95% CI includes 0)")
        
        summary_parts.extend([
            "",
            "### Clinical Interpretation:",
            await self._generate_clinical_interpretation(pooled_effect, ci, i_squared),
            "",
            "### Next Steps:",
            "- Create forest plot visualization",
            "- Assess publication bias with funnel plot",
            "- Consider subgroup analyses if heterogeneity is high"
        ])
        
        return "\n".join(summary_parts)
    
    async def _generate_clinical_interpretation(
        self, effect_size: float, ci: List[float], heterogeneity: float
    ) -> str:
        """Generate clinical interpretation of meta-analysis results."""
        abs_effect = abs(effect_size)
        
        # Effect size interpretation
        if abs_effect < 0.2:
            effect_desc = "small"
        elif abs_effect < 0.5:
            effect_desc = "moderate"
        elif abs_effect < 0.8:
            effect_desc = "large"
        else:
            effect_desc = "very large"
        
        # Precision interpretation
        ci_width = ci[1] - ci[0]
        precision_desc = "precise" if ci_width < 0.5 else "moderately precise" if ci_width < 1.0 else "imprecise"
        
        # Heterogeneity interpretation
        if heterogeneity < 25:
            het_desc = "with consistent results across studies"
        elif heterogeneity < 50:
            het_desc = "with moderate variation between studies"
        else:
            het_desc = "with substantial variation between studies that warrants investigation"
        
        direction = "beneficial" if effect_size > 0 else "harmful" if effect_size < 0 else "neutral"
        
        interpretation = f"The meta-analysis shows a {effect_desc} {direction} effect with {precision_desc} estimates, {het_desc}."
        
        if heterogeneity > 50:
            interpretation += " The high heterogeneity suggests that results may not be directly generalizable across all populations and settings."
        
        return interpretation
    
    async def _generate_quality_assessment_summary(self, quality_results: Dict[str, Any]) -> str:
        """Generate summary of quality assessment results."""
        overall = quality_results.get("overall_quality", {})
        total = sum(overall.values())
        
        summary_parts = [
            "## Study Quality Assessment Results\n",
            f"**Total studies assessed:** {total}\n",
            "### Overall Quality Distribution:"
        ]
        
        for quality_level, count in overall.items():
            percentage = (count / total) * 100 if total > 0 else 0
            summary_parts.append(f"- {quality_level.title()}: {count} ({percentage:.1f}%)")
        
        summary_parts.extend([
            "",
            "### Quality Criteria Assessment:",
            "*Individual study assessments available in detailed results*",
            "",
            "### Recommendations:",
            "- Focus analysis on high and medium quality studies",
            "- Consider sensitivity analysis excluding low quality studies",
            "- Report quality assessment in systematic review methodology"
        ])
        
        return "\n".join(summary_parts)
    
    async def _generate_bias_assessment_summary(self, bias_results: Dict[str, Any]) -> str:
        """Generate summary of publication bias assessment."""
        indicators = bias_results.get("bias_indicators", {})
        risk_level = bias_results.get("risk_level", "unknown")
        recommendations = bias_results.get("recommendations", [])
        
        summary_parts = [
            "## Publication Bias Assessment\n",
            f"**Overall bias risk:** {risk_level.title()}\n",
            "### Bias Indicators:"
        ]
        
        for indicator, value in indicators.items():
            readable_name = indicator.replace("_", " ").title()
            summary_parts.append(f"- {readable_name}: {value:.1f}%")
        
        summary_parts.append("\n### Risk Assessment:")
        if risk_level == "low":
            summary_parts.append("The analysis shows minimal evidence of publication bias.")
        elif risk_level == "moderate":
            summary_parts.append("Some indicators of potential publication bias were detected.")
        else:
            summary_parts.append("Multiple indicators suggest potential publication bias that should be addressed.")
        
        if recommendations:
            summary_parts.append("\n### Recommendations:")
            for rec in recommendations:
                summary_parts.append(f"- {rec}")
        
        return "\n".join(summary_parts)
    
    async def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities."""
        return [
            "Extract structured data from research abstracts using LLM",
            "Perform statistical analysis and meta-analysis",
            "Generate comprehensive research summaries and reports",
            "Export data to multiple formats (CSV, JSON, PDF)",
            "Validate extracted data quality and completeness",
            "Assess study quality using automated criteria",
            "Evaluate publication bias and study heterogeneity",
            "Create data visualizations (forest plots, funnel plots)",
            "Perform meta-analysis with effect size calculation",
            "Generate evidence-based clinical interpretations",
            "Provide statistical recommendations for research synthesis",
            "Handle large-scale data processing with batch operations"
        ]