"""Groq API service for LLM inference."""

import json
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator

from groq import AsyncGroq

from config.settings import settings
from .rate_limiter import rate_limiter

logger = logging.getLogger(__name__)


class GroqService:
    """Service for interacting with Groq's LLM API."""
    
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.groq_api_key)
        self.default_model = "mixtral-8x7b-32768"  # Good balance of speed and capability
        self.fast_model = "llama3-8b-8192"        # For quick tasks
        self.powerful_model = "llama3-70b-8192"   # For complex analysis
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> str:
        """Generate a response using Groq's LLM."""
        await rate_limiter.acquire("groq")
        
        model = model or self.default_model
        
        try:
            if stream:
                response_text = ""
                async for chunk in self._stream_response(
                    messages, model, temperature, max_tokens
                ):
                    response_text += chunk
                return response_text
            else:
                response = await self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
        
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            raise
    
    async def _stream_response(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: Optional[int]
    ) -> AsyncGenerator[str, None]:
        """Stream response from Groq API."""
        response = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True
        )
        
        async for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    async def extract_data_from_abstract(
        self,
        abstract: str,
        extraction_schema: List[Dict[str, Any]],
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extract structured data from a research abstract."""
        schema_description = "\n".join([
            f"- {field['name']} ({field['data_type']}): {field['description']}"
            for field in extraction_schema
        ])
        
        messages = [
            {
                "role": "system",
                "content": """You are an expert at extracting structured data from biomedical research abstracts.
                
Extract information according to the provided schema. Return only a valid JSON object with the extracted data.
Use null for missing information. Be precise and conservative in your extractions."""
            },
            {
                "role": "user", 
                "content": f"""Extract the following information from this research article:

Title: {title or "Not provided"}

Abstract: {abstract}

Extraction Schema:
{schema_description}

Return only a valid JSON object with the extracted data:"""
            }
        ]
        
        response = await self.generate_response(
            messages,
            model=self.default_model,
            temperature=0.1,
            max_tokens=1000
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON response, attempting to clean")
            # Try to extract JSON from response
            start_idx = response.find('{')
            end_idx = response.rfind('}')
            if start_idx >= 0 and end_idx >= 0:
                try:
                    return json.loads(response[start_idx:end_idx+1])
                except json.JSONDecodeError:
                    pass
            
            logger.error(f"Could not parse extraction response: {response}")
            return {}
    
    async def analyze_research_landscape(
        self,
        papers: List[Dict[str, Any]],
        research_question: str
    ) -> Dict[str, Any]:
        """Perform high-level analysis of the research landscape."""
        papers_summary = []
        for paper in papers[:20]:  # Limit to prevent token overflow
            summary = {
                "title": paper.get("title", ""),
                "year": paper.get("publication_date", ""),
                "abstract": paper.get("abstract", "")[:500]  # Truncate long abstracts
            }
            papers_summary.append(summary)
        
        messages = [
            {
                "role": "system",
                "content": """You are an expert biomedical researcher conducting landscape analysis.
                
Analyze the provided research papers and identify:
1. Key themes and topics
2. Research gaps
3. Emerging trends
4. Methodological approaches
5. Important findings

Provide a structured analysis in JSON format."""
            },
            {
                "role": "user",
                "content": f"""Analyze this research landscape for the question: "{research_question}"

Papers to analyze:
{json.dumps(papers_summary, indent=2)}

Provide a comprehensive analysis in JSON format with the following structure:
{{
  "summary": "Overall summary of the landscape",
  "key_themes": ["theme1", "theme2"],
  "research_gaps": ["gap1", "gap2"],
  "trends": ["trend1", "trend2"],
  "methodologies": ["method1", "method2"],
  "key_findings": ["finding1", "finding2"],
  "recommendations": ["rec1", "rec2"]
}}"""
            }
        ]
        
        response = await self.generate_response(
            messages,
            model=self.powerful_model,
            temperature=0.2,
            max_tokens=2000
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Could not parse landscape analysis: {response}")
            return {
                "summary": response,
                "key_themes": [],
                "research_gaps": [],
                "trends": [],
                "methodologies": [],
                "key_findings": [],
                "recommendations": []
            }
    
    async def generate_search_query(
        self,
        research_question: str,
        additional_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate PubMed search query from research question."""
        messages = [
            {
                "role": "system",
                "content": """You are an expert at creating effective PubMed search queries.
                
Given a research question, generate:
1. An optimized PubMed query string
2. Relevant MeSH terms
3. Key keywords
4. Suggested filters (study types, date ranges)

Return a JSON object with the search strategy."""
            },
            {
                "role": "user",
                "content": f"""Create a comprehensive PubMed search strategy for this research question:

Research Question: {research_question}

{f"Additional Context: {additional_context}" if additional_context else ""}

Return a JSON object with this structure:
{{
  "query_string": "optimized PubMed query",
  "mesh_terms": ["term1", "term2"],
  "keywords": ["keyword1", "keyword2"],
  "study_types": ["clinical_trial", "review"],
  "suggested_date_range": {{"from": "2020", "to": "2024"}},
  "rationale": "explanation of the search strategy"
}}"""
            }
        ]
        
        response = await self.generate_response(
            messages,
            model=self.default_model,
            temperature=0.2,
            max_tokens=1000
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Could not parse search query response: {response}")
            return {
                "query_string": research_question,
                "mesh_terms": [],
                "keywords": [research_question],
                "study_types": [],
                "suggested_date_range": {"from": "2020", "to": "2024"},
                "rationale": "Default fallback query"
            }
    
    async def screen_abstract_relevance(
        self,
        abstract: str,
        inclusion_criteria: str,
        exclusion_criteria: str,
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """Screen abstract for relevance based on inclusion/exclusion criteria."""
        messages = [
            {
                "role": "system",
                "content": """You are an expert systematic reviewer screening research papers.
                
Evaluate whether the paper meets the inclusion criteria and doesn't meet exclusion criteria.
Provide a decision with clear reasoning."""
            },
            {
                "role": "user",
                "content": f"""Screen this paper for inclusion in a systematic review:

Title: {title or "Not provided"}

Abstract: {abstract}

Inclusion Criteria: {inclusion_criteria}

Exclusion Criteria: {exclusion_criteria}

Provide your screening decision in JSON format:
{{
  "decision": "include" or "exclude",
  "confidence": 0.0-1.0,
  "reasoning": "detailed explanation",
  "criteria_met": ["criteria that are met"],
  "criteria_not_met": ["criteria that are not met"]
}}"""
            }
        ]
        
        response = await self.generate_response(
            messages,
            model=self.default_model,
            temperature=0.1,
            max_tokens=500
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Could not parse screening response: {response}")
            return {
                "decision": "exclude",
                "confidence": 0.0,
                "reasoning": "Unable to process screening",
                "criteria_met": [],
                "criteria_not_met": []
            }