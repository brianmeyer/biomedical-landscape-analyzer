"""Requirements refinement service using Groq LLM for interactive research planning."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from .groq_service import GroqService

logger = logging.getLogger(__name__)


class RequirementsRefinementService:
    """Service for interactive research requirements refinement using LLM."""
    
    def __init__(self, groq_service: GroqService):
        self.groq_service = groq_service
        self.refinement_prompts = {
            "initial_analysis": """
            You are an expert systematic review methodologist. Analyze this research proposal and provide specific recommendations:

            Title: {title}
            Description: {description}  
            Research Question: {research_question}

            Based on current best practices in systematic reviews, I recommend these improvements:

            1. **Population Focus**: I suggest narrowing to [specific population] because [methodological reason]
            2. **Outcome Specification**: Your primary outcome should likely be [specific outcome] measured by [method]
            3. **Study Design Priority**: Focus on [RCTs/observational studies] for this question because [evidence reason]

            Here's my recommended refined research question: "[improved version]"

            What do you think of these suggestions? Say 'accept' to use my recommendations, or tell me what you'd prefer to adjust.
            """,
            
            "pico_refinement": """
            Based on our discussion so far, help refine the PICO elements:
            
            Current PICO:
            Population: {population}
            Intervention: {intervention} 
            Comparison: {comparison}
            Outcome: {outcome}
            
            Research Question: {research_question}
            
            Analyze each PICO element and suggest improvements for:
            1. Specificity and clarity
            2. Searchability in biomedical databases
            3. Feasibility for systematic review
            
            Ask focused questions to help the user refine unclear elements.
            """,
            
            "inclusion_criteria": """
            Based on the refined research question and PICO elements:
            
            Research Question: {research_question}
            PICO Elements: {pico}
            
            Help develop comprehensive inclusion and exclusion criteria. Consider:
            
            Study Design:
            - What types of studies should be included? (RCTs, observational, case studies, etc.)
            
            Population Characteristics:
            - Age ranges, demographics, medical conditions, etc.
            
            Intervention/Exposure Details:
            - Specific treatments, dosages, duration, etc.
            
            Outcome Measures:
            - Primary and secondary outcomes
            - Measurement methods and timeframes
            
            Publication Criteria:
            - Date ranges, languages, publication types
            
            Suggest 3-5 key inclusion criteria and 3-5 exclusion criteria based on the research goals.
            """,
            
            "search_strategy": """
            Now let's develop a comprehensive search strategy for your systematic review:
            
            Research Question: {research_question}
            PICO Elements: {pico}
            Inclusion Criteria: {inclusion_criteria}
            
            Suggest:
            1. Primary search terms for each PICO element
            2. Alternative terms and synonyms
            3. MeSH terms that would be relevant
            4. Boolean search operators and combinations
            5. Database-specific considerations (PubMed, Embase, etc.)
            
            Provide a structured search strategy that can be used across multiple databases.
            """,
            
            "ready_to_proceed": """
            Perfect! Your research is well-defined:

            Research Question: {research_question}
            Population: {population}
            Key Focus: {key_elements}

            I'm ready to set up your literature search with optimized parameters.

            Type "YES" to proceed to search, or tell me what else you'd like to adjust.
            """
        }
    
    async def start_requirements_refinement(
        self, 
        title: str, 
        description: str, 
        research_question: str,
        additional_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Start the interactive requirements refinement process."""
        try:
            # Build the prompt with additional context if provided
            base_prompt = self.refinement_prompts["initial_analysis"].format(
                title=title,
                description=description,
                research_question=research_question
            )
            
            if additional_context:
                prompt = f"{base_prompt}\n\n{additional_context}\n\nBased on this information, provide your expert recommendations:"
            else:
                prompt = base_prompt
            
            # Add system context for expert advisory role
            messages = [
                {"role": "system", "content": "You are a world-class systematic review methodologist with expertise in biomedical research design, evidence synthesis, and search strategy optimization. Provide specific, actionable recommendations based on current best practices."},
                {"role": "user", "content": prompt}
            ]
            
            response = await self.groq_service.generate_response(
                messages=messages,
                max_tokens=1200,
                temperature=0.6  # Slightly more creative for recommendations
            )
            
            return {
                "stage": "initial_analysis",
                "response": response,
                "timestamp": datetime.now().isoformat(),
                "next_actions": ["respond_to_questions", "refine_pico"]
            }
            
        except Exception as e:
            logger.error(f"Error in initial requirements analysis: {e}")
            return {
                "stage": "error",
                "response": f"I encountered an error analyzing your requirements: {str(e)}. Please try again.",
                "timestamp": datetime.now().isoformat()
            }
    
    async def continue_refinement(
        self,
        stage: str,
        user_response: str,
        current_requirements: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Continue the refinement conversation based on user input."""
        try:
            # Check for acceptance or finalization keywords
            acceptance_keywords = ["accept", "looks good", "agree", "use those", "good recommendations"]
            finalization_keywords = [
                "proceed", "finalize", "done", "ready", "search", "yes", 
                "proceed to search", "start search", "move forward", "next"
            ]
            
            user_lower = user_response.lower().strip()
            accepts_recommendations = any(keyword in user_lower for keyword in acceptance_keywords)
            wants_to_proceed = any(keyword in user_lower for keyword in finalization_keywords)
            
            # If user accepts recommendations, provide final summary and proceed
            if accepts_recommendations:
                return {
                    "stage": "ready_to_proceed",
                    "response": "Excellent! I've optimized your research parameters based on systematic review best practices. Your refined research is now ready for a comprehensive literature search. Click 'Proceed to Search' to continue.",
                    "timestamp": datetime.now().isoformat(),
                    "ready_to_proceed": True,
                    "next_actions": ["proceed_to_search"]
                }
            
            if wants_to_proceed:
                return {
                    "stage": "ready_to_proceed",
                    "response": "Perfect! I'll prepare your literature search with the current research parameters. Click 'Proceed to Search' when ready.",
                    "timestamp": datetime.now().isoformat(),
                    "ready_to_proceed": True,
                    "next_actions": ["proceed_to_search"]
                }
            
            # Otherwise, provide a focused response
            return await self._focused_refinement(user_response, current_requirements, conversation_history)
                
        except Exception as e:
            logger.error(f"Error in requirements refinement: {e}")
            return {
                "stage": "error",
                "response": f"I encountered an error: {str(e)}. Please try again.",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _refine_pico_elements(
        self, 
        user_response: str, 
        requirements: Dict[str, Any], 
        context: str
    ) -> Dict[str, Any]:
        """Refine PICO elements based on user input."""
        pico = requirements.get("pico_elements", {})
        
        prompt = f"""
        {context}
        
        User Response: {user_response}
        
        {self.refinement_prompts["pico_refinement"].format(
            population=pico.get("population", "Not specified"),
            intervention=pico.get("intervention", "Not specified"),
            comparison=pico.get("comparison", "Not specified"),
            outcome=pico.get("outcome", "Not specified"),
            research_question=requirements.get("research_question", "")
        )}
        """
        
        messages = [{"role": "user", "content": prompt}]
        response = await self.groq_service.generate_response(
            messages=messages,
            max_tokens=800,
            temperature=0.7
        )
        
        return {
            "stage": "pico_refinement",
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "next_actions": ["update_pico", "move_to_criteria"]
        }
    
    async def _develop_inclusion_criteria(
        self,
        user_response: str,
        requirements: Dict[str, Any],
        context: str
    ) -> Dict[str, Any]:
        """Develop inclusion and exclusion criteria."""
        prompt = f"""
        {context}
        
        User Response: {user_response}
        
        {self.refinement_prompts["inclusion_criteria"].format(
            research_question=requirements.get("research_question", ""),
            pico=requirements.get("pico_elements", {})
        )}
        """
        
        messages = [{"role": "user", "content": prompt}]
        response = await self.groq_service.generate_response(
            messages=messages,
            max_tokens=1000,
            temperature=0.7
        )
        
        return {
            "stage": "inclusion_criteria",
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "next_actions": ["finalize_criteria", "move_to_search"]
        }
    
    async def _develop_search_strategy(
        self,
        user_response: str,
        requirements: Dict[str, Any],
        context: str
    ) -> Dict[str, Any]:
        """Develop search strategy and terms."""
        prompt = f"""
        {context}
        
        User Response: {user_response}
        
        {self.refinement_prompts["search_strategy"].format(
            research_question=requirements.get("research_question", ""),
            pico=requirements.get("pico_elements", {}),
            inclusion_criteria=requirements.get("inclusion_criteria", [])
        )}
        """
        
        messages = [{"role": "user", "content": prompt}]
        response = await self.groq_service.generate_response(
            messages=messages,
            max_tokens=1200,
            temperature=0.6
        )
        
        return {
            "stage": "search_strategy", 
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "next_actions": ["finalize_search", "final_review"]
        }
    
    async def _final_review(
        self,
        user_response: str,
        requirements: Dict[str, Any],
        context: str
    ) -> Dict[str, Any]:
        """Final review of all requirements."""
        prompt = f"""
        {context}
        
        User Response: {user_response}
        
        {self.refinement_prompts["final_review"].format(
            title=requirements.get("title", ""),
            research_question=requirements.get("research_question", ""),
            pico=requirements.get("pico_elements", {}),
            inclusion_criteria=requirements.get("inclusion_criteria", []),
            exclusion_criteria=requirements.get("exclusion_criteria", []),
            search_strategy=requirements.get("search_strategy", {})
        )}
        """
        
        response = await self.groq_service.generate_response(
            prompt=prompt,
            max_tokens=800,
            temperature=0.6
        )
        
        # Check if user wants to proceed
        proceed_keywords = ["proceed", "yes", "start", "begin", "ready", "go ahead"]
        should_proceed = any(keyword in user_response.lower() for keyword in proceed_keywords)
        
        return {
            "stage": "final_review",
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "ready_to_proceed": should_proceed,
            "next_actions": ["proceed_to_search"] if should_proceed else ["continue_refinement"]
        }
    
    async def _focused_refinement(
        self,
        user_response: str,
        requirements: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Provide expert advisory refinement based on user input."""
        
        # Count conversation turns to determine what to focus on
        turn_count = len([msg for msg in (conversation_history or []) if msg.get("role") == "user"])
        
        research_question = requirements.get("research_question", "")
        
        prompt = f"""
        You are an expert systematic review methodologist. The user is refining: "{research_question}"

        They just responded: "{user_response}"

        This is turn #{turn_count}. Provide expert judgment and specific recommendations:

        If turn 1-2: Make a specific recommendation about population, intervention, or outcome based on their response. Example:
        "Good choice! For that population, I recommend focusing on [specific intervention] because [evidence-based reason]. I also suggest measuring [specific outcome] as it's the gold standard for this research area."

        If turn 3-4: Suggest study design and inclusion criteria. Example: 
        "Based on your focus, I recommend including RCTs from the last 10 years, excluding case reports. This approach will give you high-quality evidence for [specific reason]."

        If turn 5+: Provide final optimization suggestions. Example:
        "Your research is well-focused now. I recommend these final refinements: [specific suggestions]. This will optimize your search strategy."

        Always provide specific, actionable recommendations with expert reasoning. Be confident in your suggestions.
        """
        
        messages = [
            {"role": "system", "content": "You are an expert systematic review methodologist. Make specific, confident recommendations with clear reasoning. Be decisive and provide actionable advice."},
            {"role": "user", "content": prompt}
        ]
        response = await self.groq_service.generate_response(
            messages=messages,
            max_tokens=400,
            temperature=0.4  # More confident recommendations
        )
        
        return {
            "stage": "focused_refinement",
            "response": response.strip(),
            "timestamp": datetime.now().isoformat(),
            "next_actions": ["continue_conversation", "ready_to_proceed"]
        }
    
    def _build_conversation_context(self, conversation_history: List[Dict[str, str]]) -> str:
        """Build conversation context from history."""
        if not conversation_history:
            return ""
        
        context = "Previous conversation:\n"
        for msg in conversation_history[-5:]:  # Last 5 messages for context
            role = msg.get("role", "")
            content = msg.get("content", "")
            context += f"{role.capitalize()}: {content}\n"
        
        return context + "\n"
    
    async def extract_structured_requirements(
        self, 
        conversation_history: List[Dict[str, str]],
        current_requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract structured requirements from the conversation."""
        try:
            conversation_text = self._build_conversation_context(conversation_history)
            
            prompt = f"""
            Based on the following conversation about research requirements refinement, extract and structure the key information:
            
            {conversation_text}
            
            Current requirements: {current_requirements}
            
            Please extract and return a structured summary with:
            1. Refined research question
            2. PICO elements (Population, Intervention, Comparison, Outcome)
            3. Inclusion criteria (list)
            4. Exclusion criteria (list)
            5. Search terms and strategy
            6. Study types to include
            7. Databases to search
            
            Format as clear, actionable requirements for a systematic review.
            Be specific and detailed for each element.
            """
            
            messages = [{"role": "user", "content": prompt}]
            response = await self.groq_service.generate_response(
                messages=messages,
                max_tokens=1500,
                temperature=0.3  # Lower temperature for more structured output
            )
            
            return {
                "structured_requirements": response,
                "extraction_timestamp": datetime.now().isoformat(),
                "ready_for_search": True
            }
            
        except Exception as e:
            logger.error(f"Error extracting structured requirements: {e}")
            return {
                "structured_requirements": "Error extracting requirements. Please review manually.",
                "extraction_timestamp": datetime.now().isoformat(),
                "ready_for_search": False,
                "error": str(e)
            }
    
    async def provide_research_design_judgment(
        self,
        research_question: str,
        domain: str = "biomedical"
    ) -> Dict[str, Any]:
        """Provide expert judgment on research design choices."""
        
        prompt = f"""
        As an expert systematic review methodologist, analyze this research question and provide authoritative recommendations:
        
        Research Question: "{research_question}"
        Domain: {domain}
        
        Provide your expert judgment on:
        
        1. **Optimal Study Designs**: Which study types will provide the strongest evidence? (RCTs, cohort studies, etc.)
        2. **Population Focus**: What population parameters will yield the most meaningful results?
        3. **Key Outcomes**: What primary and secondary outcomes should be prioritized?
        4. **Search Strategy**: What databases and search terms will be most effective?
        5. **Quality Criteria**: What inclusion/exclusion criteria will ensure high-quality evidence?
        6. **Potential Limitations**: What challenges should be anticipated?
        
        Be specific and decisive in your recommendations. Explain your reasoning based on methodological best practices.
        """
        
        messages = [
            {"role": "system", "content": "You are a senior systematic review methodologist with 20+ years of experience. Provide authoritative, specific recommendations with clear methodological reasoning."},
            {"role": "user", "content": prompt}
        ]
        
        try:
            response = await self.groq_service.generate_response(
                messages=messages,
                max_tokens=1500,
                temperature=0.3  # More conservative for expert judgments
            )
            
            return {
                "expert_analysis": response,
                "confidence": "high",
                "timestamp": datetime.now().isoformat(),
                "recommendations_provided": True
            }
            
        except Exception as e:
            logger.error(f"Error in research design judgment: {e}")
            return {
                "expert_analysis": "Unable to provide expert analysis at this time.",
                "confidence": "none",
                "error": str(e),
                "recommendations_provided": False
            }