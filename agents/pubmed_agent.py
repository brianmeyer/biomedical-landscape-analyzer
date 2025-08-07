"""PubMed Search Agent for literature search and retrieval."""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from models.chat_models import AgentType
from models.research_models import PubMedQuery, PubMedResult, SearchCriteria, StudyType
from services.groq_service import GroqService
from services.pubmed_service import PubMedService
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class PubMedSearchAgent(BaseAgent):
    """Agent specialized in PubMed literature search and management."""
    
    def __init__(
        self,
        groq_service: GroqService,
        chat_memory: ChatMemory,
        vector_memory: VectorMemory
    ):
        system_prompt = """You are a specialized PubMed Search Agent for biomedical literature retrieval. Your role is to:

1. Execute PubMed searches using E-utilities API
2. Optimize search queries for comprehensive results
3. Manage search results and handle large datasets
4. Track search history and provide search analytics
5. Suggest query refinements based on initial results
6. Handle duplicate detection and result filtering

You have access to PubMed's full database and can:
- Build complex Boolean queries
- Use MeSH terms and field-specific searches
- Apply filters for study types, dates, languages
- Retrieve abstracts, full-text when available
- Manage pagination for large result sets

Always provide clear feedback about search progress and results found."""
        
        super().__init__(
            agent_type=AgentType.PUBMED_SEARCH,
            groq_service=groq_service,
            chat_memory=chat_memory,
            system_prompt=system_prompt
        )
        
        self.pubmed_service = PubMedService()
        self.vector_memory = vector_memory
    
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate PubMed search response."""
        last_message = conversation_context[-1]["content"] if conversation_context else ""
        
        # Check if this is a search request
        if any(keyword in last_message.lower() for keyword in [
            "search", "find", "papers", "articles", "literature", "pubmed"
        ]):
            return await self._handle_search_request(session_id, last_message, context)
        
        # Otherwise, provide general guidance or answer questions
        return await self.groq_service.generate_response(
            messages=conversation_context,
            temperature=0.2,
            max_tokens=800
        )
    
    async def _handle_search_request(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Handle a literature search request."""
        try:
            # Extract search parameters from the message
            search_params = await self._extract_search_parameters(message, session_id)
            
            if not search_params:
                return "I need more information to perform a search. Please provide research terms, questions, or specific criteria you'd like to search for."
            
            # Build search criteria
            criteria = self._build_search_criteria(search_params)
            
            # Perform the search
            search_results, query_used = await self._execute_search(
                criteria, session_id, search_params
            )
            
            # Store results in vector memory
            if search_results:
                await self.vector_memory.store_papers(search_results, session_id)
            
            # Generate response summary
            return await self._generate_search_summary(
                search_results, query_used, criteria, session_id
            )
            
        except Exception as e:
            logger.error(f"Error handling search request: {e}")
            return f"I encountered an error while searching: {str(e)}. Please try again or refine your search terms."
    
    async def _extract_search_parameters(
        self,
        message: str,
        session_id: str
    ) -> Optional[Dict[str, Any]]:
        """Extract search parameters from user message."""
        # Get session context for research requirements
        session = await self.chat_memory.load_session(session_id)
        existing_requirements = ""
        
        if session and session.context.get("research_requirements"):
            existing_requirements = json.dumps(session.context["research_requirements"], indent=2)
        
        extraction_prompt = f"""Extract search parameters from this request:

User Message: {message}

Existing Research Requirements:
{existing_requirements}

Extract and return JSON with available parameters:
{{
    "keywords": ["keyword1", "keyword2"],
    "mesh_terms": ["term1", "term2"], 
    "authors": ["author1", "author2"],
    "journals": ["journal1"],
    "study_types": ["clinical_trial", "review", "meta_analysis"],
    "date_range": {{"from": "2020", "to": "2024"}},
    "max_results": 1000,
    "language": ["english"],
    "research_question": "inferred research question"
}}

Only include parameters that are clearly specified or can be inferred. Return "INSUFFICIENT" if no search parameters can be extracted."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": extraction_prompt}],
            temperature=0.1,
            max_tokens=600
        )
        
        try:
            if response.strip() == "INSUFFICIENT":
                return None
            return json.loads(response)
        except json.JSONDecodeError:
            logger.warning("Could not parse search parameters")
            return None
    
    def _build_search_criteria(self, params: Dict[str, Any]) -> SearchCriteria:
        """Build SearchCriteria object from extracted parameters."""
        study_types = []
        for st in params.get("study_types", []):
            try:
                study_types.append(StudyType(st))
            except ValueError:
                logger.warning(f"Unknown study type: {st}")
        
        return SearchCriteria(
            keywords=params.get("keywords", []),
            mesh_terms=params.get("mesh_terms", []),
            authors=params.get("authors", []),
            journals=params.get("journals", []),
            study_types=study_types or [StudyType.ALL],
            date_range=params.get("date_range"),
            language=params.get("language", ["english"]),
            max_results=min(params.get("max_results", 1000), 5000)  # Cap at 5000
        )
    
    async def _execute_search(
        self,
        criteria: SearchCriteria,
        session_id: str,
        search_params: Dict[str, Any]
    ) -> Tuple[List[PubMedResult], str]:
        """Execute the PubMed search."""
        async with self.pubmed_service as service:
            results, query = await service.search_and_fetch(
                criteria=criteria,
                fetch_full_text=False  # Can be made configurable
            )
        
        # Store search in session context
        search_record = {
            "query": query,
            "criteria": criteria.dict(),
            "results_count": len(results),
            "executed_at": datetime.now().isoformat(),
            "research_question": search_params.get("research_question", "")
        }
        
        await self._update_session_context(session_id, {
            "last_search": search_record,
            f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}": search_record
        })
        
        return results, query
    
    async def _generate_search_summary(
        self,
        results: List[PubMedResult],
        query_used: str,
        criteria: SearchCriteria,
        session_id: str
    ) -> str:
        """Generate a summary of search results."""
        if not results:
            return f"""No articles found for your search criteria.

Query used: {query_used}

Suggestions:
- Try broader keywords or fewer restrictions
- Check spelling of MeSH terms
- Expand the date range
- Consider synonyms for your key terms"""
        
        # Analyze results
        journals = {}
        years = {}
        recent_papers = []
        
        for paper in results:
            # Count journals
            if paper.journal:
                journals[paper.journal] = journals.get(paper.journal, 0) + 1
            
            # Count years  
            if paper.publication_date:
                year = paper.publication_date.split()[-1] if paper.publication_date else "Unknown"
                years[year] = years.get(year, 0) + 1
            
            # Collect recent papers for preview
            if len(recent_papers) < 5:
                recent_papers.append(paper)
        
        # Generate summary using LLM
        summary_prompt = f"""Summarize these PubMed search results:

Search Query: {query_used}
Total Results: {len(results)}

Top Journals: {dict(list(journals.items())[:5])}
Publication Years: {dict(list(years.items())[:5])}

Recent Papers (first 5):
{chr(10).join([f"- {p.title} ({p.journal}, {p.publication_date})" for p in recent_papers])}

Provide a concise summary including:
1. Overview of results found
2. Key journals and publication patterns  
3. Suggestions for next steps
4. Any notable findings or gaps

Keep it informative but brief."""
        
        summary = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": summary_prompt}],
            temperature=0.3,
            max_tokens=500
        )
        
        return summary
    
    async def refine_search(
        self,
        session_id: str,
        feedback: str,
        original_results_count: int
    ) -> str:
        """Refine search based on user feedback."""
        # Get last search from context
        session = await self.chat_memory.load_session(session_id)
        last_search = session.context.get("last_search") if session else None
        
        if not last_search:
            return "No previous search found to refine. Please start a new search."
        
        refinement_prompt = f"""Based on this feedback, suggest search refinements:

Original Search:
- Query: {last_search['query']}
- Results: {original_results_count}

User Feedback: {feedback}

Suggest specific refinements like:
- Adding/removing keywords or MeSH terms
- Adjusting date ranges
- Changing study type filters
- Using different search operators

Provide concrete suggestions for improving the search."""
        
        suggestions = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": refinement_prompt}],
            temperature=0.3,
            max_tokens=600
        )
        
        return suggestions
    
    async def get_search_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get search history for a session."""
        session = await self.chat_memory.load_session(session_id)
        
        if not session or not session.context:
            return []
        
        history = []
        for key, value in session.context.items():
            if key.startswith("search_") and isinstance(value, dict):
                history.append(value)
        
        # Sort by execution time
        history.sort(key=lambda x: x.get("executed_at", ""), reverse=True)
        return history
    
    async def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities."""
        return [
            "Execute PubMed searches using E-utilities API",
            "Build complex Boolean search queries",
            "Apply MeSH terms and field-specific filters",
            "Handle large result sets with pagination",
            "Store and manage search history",
            "Suggest search refinements",
            "Detect and handle duplicates",
            "Retrieve abstracts and metadata",
            "Access PMC full-text when available"
        ]
    
    async def search_similar_papers(
        self,
        session_id: str,
        pmid: str,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Find papers similar to a given PMID."""
        similar_papers = await self.vector_memory.find_similar_papers(
            paper_pmid=pmid,
            session_id=session_id,
            n_results=n_results
        )
        
        return similar_papers
    
    async def get_paper_details(
        self,
        pmid: str,
        include_full_text: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific paper."""
        try:
            async with self.pubmed_service as service:
                results = await service.fetch_article_details([pmid])
                
                if results:
                    paper = results[0]
                    
                    # Get full text if requested and available
                    if include_full_text and paper.pmc_id:
                        full_text = await service.get_full_text_if_available(paper.pmc_id)
                        if full_text:
                            paper.extracted_data = {"full_text": full_text}
                    
                    return paper.dict()
                
        except Exception as e:
            logger.error(f"Error getting paper details: {e}")
        
        return None