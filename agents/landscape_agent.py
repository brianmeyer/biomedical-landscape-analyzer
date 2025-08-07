"""Landscape Analysis Agent for semantic search and pattern identification."""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from collections import defaultdict, Counter
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

from models.chat_models import AgentType
from models.research_models import PubMedResult
from models.analysis_models import (
    AnalysisResult, AnalysisType, LandscapeCluster, 
    LandscapeInsight, DataExtraction
)
from services.groq_service import GroqService
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class LandscapeAnalysisAgent(BaseAgent):
    """Agent specialized in landscape analysis and pattern identification."""
    
    def __init__(
        self,
        groq_service: GroqService,
        chat_memory: ChatMemory,
        vector_memory: VectorMemory
    ):
        system_prompt = """You are a specialized Landscape Analysis Agent for biomedical research. Your role is to:

1. Perform semantic searches across stored research papers
2. Identify patterns, clusters, and themes in literature
3. Screen papers based on inclusion/exclusion criteria
4. Generate insights about research gaps and trends
5. Create visualizations and network analysis
6. Provide evidence-based recommendations

You have access to:
- Vector similarity search across paper embeddings
- Advanced clustering algorithms for topic discovery
- Citation network analysis capabilities
- Statistical analysis tools for trend identification
- Visualization generation for research landscapes

Your analysis should be rigorous, evidence-based, and actionable for researchers."""
        
        super().__init__(
            agent_type=AgentType.LANDSCAPE_ANALYSIS,
            groq_service=groq_service,
            chat_memory=chat_memory,
            system_prompt=system_prompt
        )
        
        self.vector_memory = vector_memory
    
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate landscape analysis response."""
        last_message = conversation_context[-1]["content"] if conversation_context else ""
        
        # Check what type of analysis is requested
        analysis_keywords = {
            "clusters": self._handle_clustering_request,
            "patterns": self._handle_pattern_analysis,
            "gaps": self._handle_gap_analysis,
            "trends": self._handle_trend_analysis,
            "screen": self._handle_screening_request,
            "landscape": self._handle_landscape_overview,
            "similar": self._handle_similarity_search,
            "insights": self._handle_insight_generation,
            "visualize": self._handle_visualization_request
        }
        
        for keyword, handler in analysis_keywords.items():
            if keyword in last_message.lower():
                return await handler(session_id, last_message, context)
        
        # Default response for general questions
        return await self.groq_service.generate_response(
            messages=conversation_context,
            temperature=0.3,
            max_tokens=800
        )
    
    async def _handle_clustering_request(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle clustering analysis request."""
        try:
            # Get papers from vector memory
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if len(papers) < 3:
                return "I need at least 3 papers to perform meaningful clustering analysis. Please search for more papers first."
            
            # Perform clustering analysis
            clusters = await self._perform_clustering(papers, session_id)
            
            # Generate insights from clusters
            insights = await self._analyze_clusters(clusters, papers, session_id)
            
            # Store analysis results
            analysis_result = await self._create_analysis_result(
                session_id=session_id,
                analysis_type=AnalysisType.CLUSTERING,
                clusters=clusters,
                insights=insights,
                papers=papers
            )
            
            # Update session context
            await self._update_session_context(session_id, {
                "last_analysis": analysis_result.dict(),
                "clusters": [cluster.dict() for cluster in clusters]
            })
            
            return await self._generate_clustering_summary(clusters, insights, len(papers))
            
        except Exception as e:
            logger.error(f"Error in clustering analysis: {e}")
            return f"I encountered an error during clustering analysis: {str(e)}. Please try again."
    
    async def _handle_pattern_analysis(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle pattern analysis request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not papers:
                return "No papers found for pattern analysis. Please search for papers first."
            
            patterns = await self._identify_patterns(papers, session_id)
            
            # Update session context
            await self._update_session_context(session_id, {
                "patterns": patterns
            })
            
            return await self._generate_pattern_summary(patterns, len(papers))
            
        except Exception as e:
            logger.error(f"Error in pattern analysis: {e}")
            return f"I encountered an error during pattern analysis: {str(e)}. Please try again."
    
    async def _handle_gap_analysis(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle research gap analysis request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            session = await self.chat_memory.load_session(session_id)
            
            research_question = ""
            if session and session.context.get("research_requirements"):
                req = session.context["research_requirements"]
                research_question = req.get("research_question", "")
            
            gaps = await self._identify_research_gaps(papers, research_question)
            
            await self._update_session_context(session_id, {"research_gaps": gaps})
            
            return await self._generate_gap_analysis_summary(gaps, research_question)
            
        except Exception as e:
            logger.error(f"Error in gap analysis: {e}")
            return f"I encountered an error during gap analysis: {str(e)}. Please try again."
    
    async def _handle_trend_analysis(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle trend analysis request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            
            trends = await self._analyze_trends(papers)
            
            await self._update_session_context(session_id, {"trends": trends})
            
            return await self._generate_trend_summary(trends, len(papers))
            
        except Exception as e:
            logger.error(f"Error in trend analysis: {e}")
            return f"I encountered an error during trend analysis: {str(e)}. Please try again."
    
    async def _handle_screening_request(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle paper screening request."""
        try:
            # Extract screening criteria from message and session context
            criteria = await self._extract_screening_criteria(message, session_id)
            
            if not criteria:
                return "I need clear inclusion and exclusion criteria to screen papers. Please provide your screening criteria."
            
            papers = await self.vector_memory.get_session_papers(session_id)
            screening_results = await self._screen_papers(papers, criteria)
            
            await self._update_session_context(session_id, {
                "screening_results": screening_results,
                "screening_criteria": criteria
            })
            
            return await self._generate_screening_summary(screening_results, criteria)
            
        except Exception as e:
            logger.error(f"Error in screening: {e}")
            return f"I encountered an error during screening: {str(e)}. Please try again."
    
    async def _handle_landscape_overview(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle landscape overview request."""
        try:
            papers = await self.vector_memory.get_session_papers(session_id)
            session = await self.chat_memory.load_session(session_id)
            
            research_question = ""
            if session and session.context.get("research_requirements"):
                req = session.context["research_requirements"]
                research_question = req.get("research_question", "")
            
            # Perform comprehensive landscape analysis
            landscape_data = await self.groq_service.analyze_research_landscape(
                [paper.dict() for paper in papers], research_question
            )
            
            await self._update_session_context(session_id, {
                "landscape_analysis": landscape_data
            })
            
            return await self._generate_landscape_overview(landscape_data, len(papers))
            
        except Exception as e:
            logger.error(f"Error in landscape analysis: {e}")
            return f"I encountered an error during landscape analysis: {str(e)}. Please try again."
    
    async def _handle_similarity_search(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle similarity search request."""
        try:
            # Extract PMID or search terms from message
            search_params = await self._extract_similarity_params(message)
            
            if search_params.get("pmid"):
                results = await self.vector_memory.find_similar_papers(
                    paper_pmid=search_params["pmid"],
                    session_id=session_id,
                    n_results=search_params.get("n_results", 10)
                )
            elif search_params.get("query"):
                results = await self.vector_memory.semantic_search(
                    query=search_params["query"],
                    session_id=session_id,
                    n_results=search_params.get("n_results", 10)
                )
            else:
                return "Please specify either a PMID for similar papers or search terms for semantic search."
            
            return await self._generate_similarity_results(results, search_params)
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            return f"I encountered an error during similarity search: {str(e)}. Please try again."
    
    async def _handle_insight_generation(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle insight generation request."""
        try:
            # Get existing analysis from session context
            session = await self.chat_memory.load_session(session_id)
            existing_analysis = {}
            
            if session and session.context:
                existing_analysis = {
                    "clusters": session.context.get("clusters", []),
                    "patterns": session.context.get("patterns", {}),
                    "gaps": session.context.get("research_gaps", []),
                    "trends": session.context.get("trends", {}),
                    "landscape": session.context.get("landscape_analysis", {})
                }
            
            insights = await self._generate_comprehensive_insights(
                session_id, existing_analysis
            )
            
            await self._update_session_context(session_id, {"insights": insights})
            
            return await self._format_insights_response(insights)
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return f"I encountered an error generating insights: {str(e)}. Please try again."
    
    async def _handle_visualization_request(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle visualization request."""
        try:
            # Get analysis data from session
            session = await self.chat_memory.load_session(session_id)
            
            if not session or not session.context:
                return "No analysis data found. Please perform clustering or pattern analysis first."
            
            visualization_data = await self._create_visualizations(
                session_id, session.context
            )
            
            await self._update_session_context(session_id, {
                "visualizations": visualization_data
            })
            
            return await self._describe_visualizations(visualization_data)
            
        except Exception as e:
            logger.error(f"Error creating visualizations: {e}")
            return f"I encountered an error creating visualizations: {str(e)}. Please try again."
    
    # Helper methods for analysis
    
    async def _perform_clustering(
        self,
        papers: List[PubMedResult],
        session_id: str,
        n_clusters: Optional[int] = None
    ) -> List[LandscapeCluster]:
        """Perform clustering analysis on papers."""
        # Get embeddings
        embeddings = []
        valid_papers = []
        
        for paper in papers:
            if paper.embedding:
                embeddings.append(paper.embedding)
                valid_papers.append(paper)
        
        if len(embeddings) < 3:
            return []
        
        embeddings_array = np.array(embeddings)
        
        # Determine optimal number of clusters
        if not n_clusters:
            n_clusters = min(len(valid_papers) // 3, 8)  # Max 8 clusters
            n_clusters = max(n_clusters, 2)  # Min 2 clusters
        
        # Perform K-means clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        cluster_labels = kmeans.fit_predict(embeddings_array)
        
        # Create cluster objects
        clusters = []
        for i in range(n_clusters):
            cluster_papers = [paper for j, paper in enumerate(valid_papers) if cluster_labels[j] == i]
            
            if not cluster_papers:
                continue
            
            # Extract common keywords and themes
            all_keywords = []
            all_mesh = []
            for paper in cluster_papers:
                all_keywords.extend(paper.keywords or [])
                all_mesh.extend(paper.mesh_terms or [])
            
            top_keywords = [word for word, _ in Counter(all_keywords).most_common(10)]
            top_mesh = [term for term, _ in Counter(all_mesh).most_common(10)]
            
            # Calculate cluster properties
            cluster_embeddings = [paper.embedding for paper in cluster_papers if paper.embedding]
            if cluster_embeddings:
                cluster_center = np.mean(cluster_embeddings, axis=0)
                similarities = [
                    cosine_similarity([emb], [cluster_center])[0][0] 
                    for emb in cluster_embeddings
                ]
                coherence_score = float(np.mean(similarities))
            else:
                coherence_score = 0.0
            
            cluster = LandscapeCluster(
                id=f"cluster_{session_id}_{i}",
                name=f"Cluster {i+1}: {', '.join(top_keywords[:3])}",
                description=await self._generate_cluster_description(cluster_papers, top_keywords[:5]),
                papers=[paper.pmid for paper in cluster_papers],
                keywords=top_keywords,
                mesh_terms=top_mesh,
                size=len(cluster_papers),
                coherence_score=coherence_score
            )
            
            clusters.append(cluster)
        
        return clusters
    
    async def _generate_cluster_description(
        self,
        papers: List[PubMedResult],
        keywords: List[str]
    ) -> str:
        """Generate description for a cluster."""
        paper_titles = [paper.title for paper in papers[:5]]  # First 5 titles
        
        prompt = f"""Describe this research cluster based on the following information:

Keywords: {', '.join(keywords)}
Paper titles: {'; '.join(paper_titles)}
Number of papers: {len(papers)}

Provide a concise description (2-3 sentences) of what this cluster represents in terms of research themes and focus areas."""
        
        description = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=200
        )
        
        return description
    
    async def _analyze_clusters(
        self,
        clusters: List[LandscapeCluster],
        papers: List[PubMedResult],
        session_id: str
    ) -> List[LandscapeInsight]:
        """Analyze clusters to generate insights."""
        insights = []
        
        for cluster in clusters:
            # Temporal analysis
            cluster_papers = [p for p in papers if p.pmid in cluster.papers]
            
            if cluster_papers:
                dates = []
                for paper in cluster_papers:
                    if paper.publication_date:
                        try:
                            year = int(paper.publication_date.split()[-1])
                            dates.append(year)
                        except (ValueError, IndexError):
                            continue
                
                if dates:
                    earliest_year = min(dates)
                    latest_year = max(dates)
                    
                    # Generate temporal insight
                    insight = LandscapeInsight(
                        id=f"insight_{cluster.id}_temporal",
                        research_session_id=session_id,
                        insight_type="trend",
                        title=f"Temporal Pattern in {cluster.name}",
                        description=f"This research area spans from {earliest_year} to {latest_year}, with {len(dates)} papers. Research activity {'increased' if latest_year - earliest_year > 5 else 'remained steady'} over time.",
                        supporting_papers=cluster.papers,
                        evidence_strength="moderate" if len(dates) > 5 else "weak",
                        confidence_score=0.8 if len(dates) > 10 else 0.6
                    )
                    insights.append(insight)
        
        return insights
    
    async def _identify_patterns(
        self,
        papers: List[PubMedResult],
        session_id: str
    ) -> Dict[str, Any]:
        """Identify patterns in the research papers."""
        patterns = {
            "methodology_patterns": {},
            "temporal_patterns": {},
            "journal_patterns": {},
            "author_patterns": {},
            "keyword_patterns": {}
        }
        
        # Analyze methodological patterns
        study_types = Counter()
        for paper in papers:
            if paper.study_type:
                study_types[paper.study_type] += 1
        
        patterns["methodology_patterns"] = dict(study_types.most_common())
        
        # Temporal patterns
        years = []
        for paper in papers:
            if paper.publication_date:
                try:
                    year = int(paper.publication_date.split()[-1])
                    years.append(year)
                except (ValueError, IndexError):
                    continue
        
        if years:
            year_counts = Counter(years)
            patterns["temporal_patterns"] = {
                "year_distribution": dict(year_counts),
                "earliest_year": min(years),
                "latest_year": max(years),
                "peak_year": year_counts.most_common(1)[0][0] if year_counts else None
            }
        
        # Journal patterns
        journal_counts = Counter()
        for paper in papers:
            if paper.journal:
                journal_counts[paper.journal] += 1
        
        patterns["journal_patterns"] = dict(journal_counts.most_common(10))
        
        # Keyword patterns
        all_keywords = []
        for paper in papers:
            all_keywords.extend(paper.keywords or [])
        
        keyword_counts = Counter(all_keywords)
        patterns["keyword_patterns"] = dict(keyword_counts.most_common(20))
        
        return patterns
    
    async def _identify_research_gaps(
        self,
        papers: List[PubMedResult],
        research_question: str
    ) -> List[Dict[str, Any]]:
        """Identify research gaps based on papers and research question."""
        # Prepare data for gap analysis
        papers_data = []
        for paper in papers[:20]:  # Limit for token constraints
            papers_data.append({
                "title": paper.title,
                "abstract": (paper.abstract or "")[:300],  # Truncate long abstracts
                "year": paper.publication_date,
                "keywords": paper.keywords[:5] if paper.keywords else []
            })
        
        prompt = f"""Analyze these research papers for the question: "{research_question}"

Papers: {json.dumps(papers_data, indent=2)}

Identify research gaps by looking for:
1. Underexplored areas or populations
2. Methodological limitations
3. Contradictory findings that need resolution
4. Missing comparisons or interventions
5. Temporal gaps (outdated research areas)

Return a JSON array of gaps with this structure:
[{{
  "gap_type": "methodological|population|temporal|comparative|evidence",
  "title": "Brief gap title",
  "description": "Detailed description of the gap",
  "evidence": "Why this is a gap based on the papers",
  "priority": "high|medium|low",
  "potential_impact": "Description of research impact if addressed"
}}]"""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1500
        )
        
        try:
            gaps = json.loads(response)
            return gaps if isinstance(gaps, list) else []
        except json.JSONDecodeError:
            logger.warning("Could not parse gap analysis response")
            return []
    
    async def _analyze_trends(self, papers: List[PubMedResult]) -> Dict[str, Any]:
        """Analyze trends in the research papers."""
        trends = {
            "temporal_trends": {},
            "keyword_trends": {},
            "methodology_trends": {},
            "publication_trends": {}
        }
        
        # Group papers by year
        papers_by_year = defaultdict(list)
        for paper in papers:
            if paper.publication_date:
                try:
                    year = int(paper.publication_date.split()[-1])
                    papers_by_year[year].append(paper)
                except (ValueError, IndexError):
                    continue
        
        # Analyze temporal trends
        if papers_by_year:
            sorted_years = sorted(papers_by_year.keys())
            year_counts = [len(papers_by_year[year]) for year in sorted_years]
            
            # Simple trend analysis
            if len(year_counts) > 2:
                recent_avg = np.mean(year_counts[-3:]) if len(year_counts) >= 3 else year_counts[-1]
                earlier_avg = np.mean(year_counts[:-3]) if len(year_counts) >= 6 else np.mean(year_counts[:-1])
                
                trend_direction = "increasing" if recent_avg > earlier_avg else "decreasing"
                trends["temporal_trends"] = {
                    "direction": trend_direction,
                    "years_analyzed": len(sorted_years),
                    "total_papers": sum(year_counts),
                    "peak_year": sorted_years[np.argmax(year_counts)],
                    "recent_activity": recent_avg > 0
                }
        
        return trends
    
    async def _extract_screening_criteria(
        self,
        message: str,
        session_id: str
    ) -> Optional[Dict[str, Any]]:
        """Extract screening criteria from message."""
        # Get existing requirements from session
        session = await self.chat_memory.load_session(session_id)
        existing_criteria = ""
        
        if session and session.context.get("research_requirements"):
            req = session.context["research_requirements"]
            existing_criteria = f"""
            Existing research requirements:
            - Question: {req.get('research_question', '')}
            - Population: {req.get('population', '')}
            - Intervention: {req.get('intervention', '')}
            - Comparison: {req.get('comparison', '')}
            - Outcome: {req.get('outcome', '')}
            """
        
        prompt = f"""Extract screening criteria from this request:

User message: {message}
{existing_criteria}

Extract and return JSON with screening criteria:
{{
  "inclusion_criteria": ["criterion1", "criterion2"],
  "exclusion_criteria": ["criterion1", "criterion2"],
  "study_types": ["clinical_trial", "review"],
  "date_range": {{"from": "2020", "to": "2024"}},
  "language": ["english"],
  "population": "target population",
  "min_quality_score": 0.7
}}

Return "INSUFFICIENT" if no clear criteria can be extracted."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=600
        )
        
        try:
            if response.strip() == "INSUFFICIENT":
                return None
            return json.loads(response)
        except json.JSONDecodeError:
            return None
    
    async def _screen_papers(
        self,
        papers: List[PubMedResult],
        criteria: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Screen papers based on criteria."""
        screening_results = {
            "included": [],
            "excluded": [],
            "uncertain": [],
            "summary": {}
        }
        
        inclusion_criteria = criteria.get("inclusion_criteria", [])
        exclusion_criteria = criteria.get("exclusion_criteria", [])
        
        for paper in papers:
            screening_decision = await self.groq_service.screen_abstract_relevance(
                abstract=paper.abstract or "",
                inclusion_criteria=" AND ".join(inclusion_criteria),
                exclusion_criteria=" AND ".join(exclusion_criteria),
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
                if screening_decision.get("confidence", 0) > 0.7:
                    screening_results["included"].append(decision_data)
                else:
                    screening_results["uncertain"].append(decision_data)
            else:
                screening_results["excluded"].append(decision_data)
        
        # Generate summary
        screening_results["summary"] = {
            "total_papers": len(papers),
            "included": len(screening_results["included"]),
            "excluded": len(screening_results["excluded"]),
            "uncertain": len(screening_results["uncertain"]),
            "inclusion_rate": len(screening_results["included"]) / len(papers) if papers else 0
        }
        
        return screening_results
    
    async def _extract_similarity_params(self, message: str) -> Dict[str, Any]:
        """Extract parameters for similarity search."""
        prompt = f"""Extract similarity search parameters from this message:

Message: {message}

Extract and return JSON:
{{
  "pmid": "specific PMID if mentioned",
  "query": "search terms if no PMID",
  "n_results": 10
}}

Look for PMIDs (usually 8 digits) or search terms."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=300
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Fallback extraction
            import re
            pmid_match = re.search(r'\b(\d{8})\b', message)
            if pmid_match:
                return {"pmid": pmid_match.group(1), "n_results": 10}
            else:
                return {"query": message, "n_results": 10}
    
    async def _create_analysis_result(
        self,
        session_id: str,
        analysis_type: AnalysisType,
        clusters: List[LandscapeCluster] = None,
        insights: List[LandscapeInsight] = None,
        papers: List[PubMedResult] = None
    ) -> AnalysisResult:
        """Create a comprehensive analysis result object."""
        clusters = clusters or []
        insights = insights or []
        papers = papers or []
        
        return AnalysisResult(
            id=f"analysis_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            research_session_id=session_id,
            analysis_type=analysis_type,
            summary=f"Performed {analysis_type.value} on {len(papers)} papers",
            key_findings=[cluster.description for cluster in clusters[:5]],
            clusters=clusters,
            insights=insights,
            papers_analyzed=len(papers),
            quality_score=0.8,  # Could be calculated based on paper quality
            completeness_score=min(1.0, len(papers) / 50)  # Completeness based on paper count
        )
    
    # Response generation methods
    
    async def _generate_clustering_summary(
        self,
        clusters: List[LandscapeCluster],
        insights: List[LandscapeInsight],
        total_papers: int
    ) -> str:
        """Generate summary of clustering results."""
        if not clusters:
            return f"No meaningful clusters could be identified from {total_papers} papers. This might indicate a diverse research area or the need for more papers."
        
        summary_parts = [
            f"## Clustering Analysis Results\n",
            f"**Papers analyzed:** {total_papers}",
            f"**Clusters identified:** {len(clusters)}\n"
        ]
        
        for i, cluster in enumerate(clusters, 1):
            summary_parts.extend([
                f"### Cluster {i}: {cluster.name}",
                f"- **Papers:** {cluster.size}",
                f"- **Coherence:** {cluster.coherence_score:.2f}" if cluster.coherence_score else "- **Coherence:** Not calculated",
                f"- **Description:** {cluster.description}",
                f"- **Key terms:** {', '.join(cluster.keywords[:5])}",
                ""
            ])
        
        if insights:
            summary_parts.append("### Key Insights:")
            for insight in insights[:3]:
                summary_parts.append(f"- **{insight.title}:** {insight.description}")
        
        return "\n".join(summary_parts)
    
    async def _generate_pattern_summary(
        self,
        patterns: Dict[str, Any],
        total_papers: int
    ) -> str:
        """Generate summary of pattern analysis."""
        summary_parts = [
            f"## Pattern Analysis Results\n",
            f"**Papers analyzed:** {total_papers}\n"
        ]
        
        # Methodology patterns
        if patterns.get("methodology_patterns"):
            summary_parts.append("### Study Type Distribution:")
            for study_type, count in list(patterns["methodology_patterns"].items())[:5]:
                percentage = (count / total_papers) * 100
                summary_parts.append(f"- {study_type}: {count} papers ({percentage:.1f}%)")
        
        # Temporal patterns
        if patterns.get("temporal_patterns"):
            temp = patterns["temporal_patterns"]
            summary_parts.extend([
                "\n### Temporal Patterns:",
                f"- **Publication span:** {temp.get('earliest_year')} - {temp.get('latest_year')}",
                f"- **Peak year:** {temp.get('peak_year')}" if temp.get('peak_year') else ""
            ])
        
        # Journal patterns
        if patterns.get("journal_patterns"):
            summary_parts.append("\n### Top Journals:")
            for journal, count in list(patterns["journal_patterns"].items())[:5]:
                summary_parts.append(f"- {journal}: {count} papers")
        
        # Keyword patterns
        if patterns.get("keyword_patterns"):
            summary_parts.append("\n### Most Frequent Keywords:")
            for keyword, count in list(patterns["keyword_patterns"].items())[:10]:
                summary_parts.append(f"- {keyword}: {count} papers")
        
        return "\n".join(summary_parts)
    
    async def _generate_gap_analysis_summary(
        self,
        gaps: List[Dict[str, Any]],
        research_question: str
    ) -> str:
        """Generate summary of gap analysis."""
        if not gaps:
            return f"No significant research gaps identified for the question: '{research_question}'. The literature appears to comprehensively address this research area."
        
        summary_parts = [
            f"## Research Gap Analysis\n",
            f"**Research question:** {research_question}",
            f"**Gaps identified:** {len(gaps)}\n"
        ]
        
        # Group gaps by priority
        high_priority = [g for g in gaps if g.get("priority") == "high"]
        medium_priority = [g for g in gaps if g.get("priority") == "medium"]
        
        if high_priority:
            summary_parts.append("### High Priority Gaps:")
            for gap in high_priority:
                summary_parts.extend([
                    f"**{gap['title']}** ({gap.get('gap_type', 'general')})",
                    f"- {gap['description']}",
                    f"- *Potential impact:* {gap.get('potential_impact', 'Not specified')}",
                    ""
                ])
        
        if medium_priority:
            summary_parts.append("### Medium Priority Gaps:")
            for gap in medium_priority[:3]:  # Limit to top 3
                summary_parts.extend([
                    f"**{gap['title']}**",
                    f"- {gap['description']}",
                    ""
                ])
        
        return "\n".join(summary_parts)
    
    async def _generate_trend_summary(
        self,
        trends: Dict[str, Any],
        total_papers: int
    ) -> str:
        """Generate summary of trend analysis."""
        summary_parts = [
            f"## Trend Analysis Results\n",
            f"**Papers analyzed:** {total_papers}\n"
        ]
        
        # Temporal trends
        if trends.get("temporal_trends"):
            temp_trends = trends["temporal_trends"]
            summary_parts.extend([
                "### Publication Trends:",
                f"- **Overall direction:** {temp_trends.get('direction', 'Unknown')}",
                f"- **Years covered:** {temp_trends.get('years_analyzed', 0)}",
                f"- **Peak activity:** {temp_trends.get('peak_year', 'Unknown')}",
                f"- **Recent activity:** {'Active' if temp_trends.get('recent_activity') else 'Limited'}",
                ""
            ])
        
        return "\n".join(summary_parts)
    
    async def _generate_screening_summary(
        self,
        screening_results: Dict[str, Any],
        criteria: Dict[str, Any]
    ) -> str:
        """Generate summary of screening results."""
        summary = screening_results.get("summary", {})
        
        summary_parts = [
            f"## Paper Screening Results\n",
            f"**Total papers screened:** {summary.get('total_papers', 0)}",
            f"**Included:** {summary.get('included', 0)} ({summary.get('inclusion_rate', 0):.1%})",
            f"**Excluded:** {summary.get('excluded', 0)}",
            f"**Uncertain:** {summary.get('uncertain', 0)}\n"
        ]
        
        # Show inclusion criteria
        if criteria.get("inclusion_criteria"):
            summary_parts.append("### Inclusion Criteria:")
            for criterion in criteria["inclusion_criteria"]:
                summary_parts.append(f"- {criterion}")
            summary_parts.append("")
        
        # Show some included papers
        if screening_results.get("included"):
            summary_parts.append("### Sample Included Papers:")
            for paper in screening_results["included"][:3]:
                summary_parts.extend([
                    f"**{paper['title']}** (PMID: {paper['pmid']})",
                    f"- Confidence: {paper['confidence']:.2f}",
                    f"- Reasoning: {paper['reasoning'][:100]}...",
                    ""
                ])
        
        return "\n".join(summary_parts)
    
    async def _generate_landscape_overview(
        self,
        landscape_data: Dict[str, Any],
        total_papers: int
    ) -> str:
        """Generate landscape overview summary."""
        summary_parts = [
            f"## Research Landscape Overview\n",
            f"**Papers analyzed:** {total_papers}\n",
            f"### Summary",
            landscape_data.get("summary", "No summary available"),
            ""
        ]
        
        if landscape_data.get("key_themes"):
            summary_parts.append("### Key Research Themes:")
            for theme in landscape_data["key_themes"][:7]:
                summary_parts.append(f"- {theme}")
            summary_parts.append("")
        
        if landscape_data.get("research_gaps"):
            summary_parts.append("### Identified Research Gaps:")
            for gap in landscape_data["research_gaps"][:5]:
                summary_parts.append(f"- {gap}")
            summary_parts.append("")
        
        if landscape_data.get("trends"):
            summary_parts.append("### Current Trends:")
            for trend in landscape_data["trends"][:5]:
                summary_parts.append(f"- {trend}")
            summary_parts.append("")
        
        if landscape_data.get("recommendations"):
            summary_parts.append("### Recommendations:")
            for rec in landscape_data["recommendations"][:3]:
                summary_parts.append(f"- {rec}")
        
        return "\n".join(summary_parts)
    
    async def _generate_similarity_results(
        self,
        results: List[Dict[str, Any]],
        search_params: Dict[str, Any]
    ) -> str:
        """Generate similarity search results summary."""
        if not results:
            return "No similar papers found based on your search criteria."
        
        search_type = "similar papers" if search_params.get("pmid") else "semantic search"
        
        summary_parts = [
            f"## {search_type.title()} Results\n",
            f"**Results found:** {len(results)}\n"
        ]
        
        if search_params.get("pmid"):
            summary_parts.append(f"**Reference paper:** PMID {search_params['pmid']}\n")
        elif search_params.get("query"):
            summary_parts.append(f"**Search query:** {search_params['query']}\n")
        
        summary_parts.append("### Top Results:")
        
        for i, result in enumerate(results[:10], 1):
            similarity_score = result.get('similarity_score', 0)
            summary_parts.extend([
                f"{i}. **{result.get('title', 'No title')}** (PMID: {result.get('pmid', 'Unknown')})",
                f"   - Similarity: {similarity_score:.3f}" if similarity_score else "   - Similarity: Not calculated",
                f"   - Journal: {result.get('journal', 'Unknown')}",
                f"   - Year: {result.get('publication_date', 'Unknown')}",
                ""
            ])
        
        return "\n".join(summary_parts)
    
    async def _generate_comprehensive_insights(
        self,
        session_id: str,
        existing_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate comprehensive insights from all available analysis."""
        insights = []
        
        # Combine all analysis data
        analysis_summary = {
            "clusters": len(existing_analysis.get("clusters", [])),
            "patterns": existing_analysis.get("patterns", {}),
            "gaps": existing_analysis.get("gaps", []),
            "trends": existing_analysis.get("trends", {}),
            "landscape": existing_analysis.get("landscape", {})
        }
        
        # Generate insights using LLM
        prompt = f"""Based on this comprehensive research analysis, generate key insights:

Analysis Data: {json.dumps(analysis_summary, indent=2)}

Generate insights in the following categories:
1. Methodological insights
2. Research gap insights  
3. Trend insights
4. Collaboration insights
5. Future direction insights

Return a JSON array of insights:
[{{
  "category": "methodological|gap|trend|collaboration|future",
  "title": "Insight title",
  "description": "Detailed insight description",
  "confidence": 0.0-1.0,
  "actionability": "high|medium|low"
}}]"""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500
        )
        
        try:
            insights = json.loads(response)
            return insights if isinstance(insights, list) else []
        except json.JSONDecodeError:
            logger.warning("Could not parse insights response")
            return []
    
    async def _format_insights_response(self, insights: List[Dict[str, Any]]) -> str:
        """Format insights into a readable response."""
        if not insights:
            return "No significant insights could be generated from the current analysis. Please perform more detailed analysis first (clustering, pattern analysis, gap analysis)."
        
        summary_parts = [
            f"## Research Insights\n",
            f"**Total insights:** {len(insights)}\n"
        ]
        
        # Group insights by category
        categories = {}
        for insight in insights:
            cat = insight.get("category", "general")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(insight)
        
        for category, cat_insights in categories.items():
            summary_parts.append(f"### {category.title()} Insights:")
            for insight in cat_insights:
                confidence_str = f" (Confidence: {insight.get('confidence', 0):.1f})" if insight.get('confidence') else ""
                summary_parts.extend([
                    f"**{insight['title']}**{confidence_str}",
                    f"{insight['description']}",
                    ""
                ])
        
        return "\n".join(summary_parts)
    
    async def _create_visualizations(
        self,
        session_id: str,
        session_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create visualization data from analysis results."""
        visualizations = {
            "cluster_network": None,
            "temporal_chart": None,
            "keyword_cloud": None,
            "journal_distribution": None
        }
        
        # For now, return placeholder data - in a full implementation,
        # this would generate actual visualization data using libraries like
        # plotly, networkx, etc.
        
        if session_context.get("clusters"):
            visualizations["cluster_network"] = {
                "type": "network",
                "nodes": len(session_context["clusters"]),
                "description": "Network visualization of paper clusters"
            }
        
        if session_context.get("patterns", {}).get("temporal_patterns"):
            visualizations["temporal_chart"] = {
                "type": "line_chart", 
                "data": session_context["patterns"]["temporal_patterns"],
                "description": "Timeline of publication activity"
            }
        
        return visualizations
    
    async def _describe_visualizations(self, visualization_data: Dict[str, Any]) -> str:
        """Describe available visualizations."""
        if not any(viz for viz in visualization_data.values() if viz):
            return "No visualizations could be created. Please perform analysis first (clustering, pattern analysis)."
        
        summary_parts = [
            "## Available Visualizations\n"
        ]
        
        for viz_name, viz_data in visualization_data.items():
            if viz_data:
                summary_parts.extend([
                    f"### {viz_name.replace('_', ' ').title()}",
                    f"- Type: {viz_data.get('type', 'Unknown')}",
                    f"- Description: {viz_data.get('description', 'No description')}",
                    ""
                ])
        
        summary_parts.append("*Note: In a full implementation, these would be interactive visualizations accessible through the UI.*")
        
        return "\n".join(summary_parts)
    
    async def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities."""
        return [
            "Semantic search across research paper embeddings",
            "Clustering analysis for topic discovery",
            "Pattern identification in research literature",
            "Research gap analysis and identification",
            "Trend analysis across publication timeline",
            "Paper screening based on inclusion/exclusion criteria", 
            "Similarity search for related papers",
            "Insight generation from comprehensive analysis",
            "Research landscape mapping and visualization",
            "Evidence-based recommendations for future research"
        ]