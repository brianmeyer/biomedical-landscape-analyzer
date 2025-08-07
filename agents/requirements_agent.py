"""Requirements Gathering Agent for defining research questions and criteria."""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import uuid4

from models.chat_models import AgentType
from models.research_models import ResearchQuestion, SearchCriteria, StudyType
from services.groq_service import GroqService
from db.chat_memory import ChatMemory
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class RequirementsGatheringAgent(BaseAgent):
    """Agent specialized in gathering research requirements and defining search criteria."""
    
    def __init__(self, groq_service: GroqService, chat_memory: ChatMemory):
        system_prompt = """You are a specialized Requirements Gathering Agent for biomedical research. Your role is to:

1. Help users define clear, focused research questions using structured frameworks (PICO, PECO, etc.)
2. Identify appropriate inclusion and exclusion criteria
3. Suggest relevant MeSH terms and keywords for PubMed searches
4. Determine suitable study types and date ranges
5. Break down complex research topics into searchable components

Always ask clarifying questions to ensure the research scope is well-defined. Guide users through the systematic review process step by step.

Key principles:
- Be thorough but not overwhelming
- Ask one focused question at a time
- Provide examples when helpful
- Suggest evidence-based practices for systematic reviews
- Help users think critically about their research scope

When you have enough information, provide a structured summary of the research requirements."""
        
        super().__init__(
            agent_type=AgentType.REQUIREMENTS_GATHERING,
            groq_service=groq_service,
            chat_memory=chat_memory,
            system_prompt=system_prompt
        )
    
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate requirements gathering response."""
        # Get relevant memory to understand the current research context
        last_user_message = conversation_context[-1]["content"] if conversation_context else ""
        relevant_memory = await self._get_relevant_memory(session_id, last_user_message)
        
        # Build enhanced context for the LLM
        enhanced_context = conversation_context.copy()
        
        # Add relevant memory to context if available
        if relevant_memory:
            context_prompt = self._build_context_prompt(relevant_memory, context)
            enhanced_context.insert(1, {
                "role": "system",
                "content": f"Additional context from previous conversations:\n{context_prompt}"
            })
        
        # Generate response
        response = await self.groq_service.generate_response(
            messages=enhanced_context,
            temperature=0.2,
            max_tokens=1000
        )
        
        # Check if we can extract research requirements from the conversation
        await self._extract_and_store_requirements(session_id, conversation_context, response)
        
        return response
    
    async def _extract_and_store_requirements(
        self,
        session_id: str,
        conversation: List[Dict[str, str]],
        latest_response: str
    ) -> None:
        """Extract and store research requirements from conversation."""
        try:
            # Create a prompt to extract structured requirements
            extraction_prompt = f"""Based on this conversation about research requirements, extract any structured information that has been defined:

Conversation:
{json.dumps(conversation[-6:], indent=2)}  # Last 6 messages for context

Latest Response:
{latest_response}

If clear research requirements have been established, return a JSON object with this structure:
{{
    "research_question": "the main research question",
    "pico_elements": {{
        "population": "target population",
        "intervention": "intervention or exposure", 
        "comparison": "comparison group",
        "outcome": "primary outcome"
    }},
    "inclusion_criteria": ["criterion1", "criterion2"],
    "exclusion_criteria": ["criterion1", "criterion2"],
    "mesh_terms": ["term1", "term2"],
    "keywords": ["keyword1", "keyword2"],
    "study_types": ["clinical_trial", "review"],
    "date_range": {{"from": "2020", "to": "2024"}},
    "confidence": 0.0-1.0
}}

Return "INCOMPLETE" if requirements are not yet fully defined."""
            
            extraction_response = await self.groq_service.generate_response(
                messages=[{"role": "user", "content": extraction_prompt}],
                temperature=0.1,
                max_tokens=800
            )
            
            if extraction_response.strip() != "INCOMPLETE":
                try:
                    requirements_data = json.loads(extraction_response)
                    
                    # Store in session context if confidence is high enough
                    if requirements_data.get("confidence", 0) > 0.7:
                        await self._update_session_context(session_id, {
                            "research_requirements": requirements_data,
                            "requirements_complete": True,
                            "extracted_at": str(datetime.now())
                        })
                        
                        logger.info(f"Extracted research requirements for session {session_id}")
                
                except json.JSONDecodeError:
                    logger.debug("Could not parse requirements extraction - still gathering info")
        
        except Exception as e:
            logger.error(f"Error extracting requirements: {e}")
    
    async def generate_search_strategy(
        self,
        session_id: str,
        research_question: str
    ) -> Dict[str, Any]:
        """Generate a comprehensive PubMed search strategy."""
        # Use Groq service to generate search strategy
        strategy = await self.groq_service.generate_search_query(
            research_question=research_question,
            additional_context=await self._get_session_context_string(session_id)
        )
        
        # Store the strategy in session context
        await self._update_session_context(session_id, {
            "search_strategy": strategy,
            "strategy_generated_at": str(datetime.now())
        })
        
        return strategy
    
    async def refine_research_question(
        self,
        session_id: str,
        initial_question: str,
        feedback: str
    ) -> str:
        """Refine research question based on feedback."""
        refinement_prompt = f"""Given this initial research question and feedback, provide a refined version:

Initial Question: {initial_question}

Feedback: {feedback}

Please provide:
1. A refined research question that addresses the feedback
2. Brief explanation of the changes made
3. Suggestions for further refinement if needed

Focus on making the question more specific, measurable, and suitable for systematic review."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": refinement_prompt}],
            temperature=0.3,
            max_tokens=600
        )
        
        return response
    
    async def suggest_mesh_terms(
        self,
        research_topic: str
    ) -> List[str]:
        """Suggest relevant MeSH terms for a research topic."""
        mesh_prompt = f"""Suggest relevant MeSH (Medical Subject Headings) terms for this research topic: {research_topic}

Provide 5-10 specific MeSH terms that would be most useful for a PubMed search. Focus on:
1. Main concepts and conditions
2. Interventions or exposures
3. Outcome measures
4. Population characteristics if relevant

Return only the MeSH terms, one per line."""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": mesh_prompt}],
            temperature=0.2,
            max_tokens=300
        )
        
        # Parse the response into a list
        mesh_terms = [term.strip() for term in response.split('\n') if term.strip()]
        return mesh_terms
    
    async def _get_session_context_string(self, session_id: str) -> str:
        """Get session context as a formatted string."""
        try:
            session = await self.chat_memory.load_session(session_id)
            if session and session.context:
                context_items = []
                for key, value in session.context.items():
                    if isinstance(value, dict):
                        context_items.append(f"{key}: {json.dumps(value, indent=2)}")
                    else:
                        context_items.append(f"{key}: {value}")
                return "\n".join(context_items)
        except Exception as e:
            logger.error(f"Error getting session context: {e}")
        
        return ""
    
    async def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities."""
        return [
            "Define research questions using PICO/PECO frameworks",
            "Identify inclusion and exclusion criteria",
            "Suggest MeSH terms and keywords",
            "Generate PubMed search strategies", 
            "Refine research scope and objectives",
            "Guide systematic review planning",
            "Extract structured requirements from conversations"
        ]
    
    async def validate_research_scope(
        self,
        session_id: str,
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate research scope and suggest improvements."""
        validation_prompt = f"""Evaluate this research scope for a systematic review:

Requirements: {json.dumps(requirements, indent=2)}

Assess:
1. Clarity and specificity of the research question
2. Appropriateness of inclusion/exclusion criteria
3. Completeness of search terms
4. Feasibility of the scope

Provide validation results in JSON format:
{{
    "overall_score": 0.0-1.0,
    "strengths": ["strength1", "strength2"],
    "weaknesses": ["weakness1", "weakness2"],
    "suggestions": ["suggestion1", "suggestion2"],
    "missing_elements": ["element1", "element2"]
}}"""
        
        response = await self.groq_service.generate_response(
            messages=[{"role": "user", "content": validation_prompt}],
            temperature=0.2,
            max_tokens=800
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error("Could not parse validation response")
            return {
                "overall_score": 0.5,
                "strengths": [],
                "weaknesses": ["Could not complete validation"],
                "suggestions": ["Please review requirements manually"],
                "missing_elements": []
            }