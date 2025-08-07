"""Agent Orchestrator for coordinating multi-agent workflows."""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum

from models.chat_models import AgentType, MessageRole, ChatMessage
from models.research_models import ResearchSession, PubMedResult
from services.groq_service import GroqService
from db.chat_memory import ChatMemory
from db.vector_memory import VectorMemory
from .base_agent import BaseAgent
from .requirements_agent import RequirementsGatheringAgent
from .pubmed_agent import PubMedSearchAgent
from .landscape_agent import LandscapeAnalysisAgent
from .data_processing_agent import DataProcessingAgent

logger = logging.getLogger(__name__)


class WorkflowStage(str, Enum):
    """Stages in the research workflow."""
    INITIALIZATION = "initialization"
    REQUIREMENTS_GATHERING = "requirements_gathering"
    LITERATURE_SEARCH = "literature_search"
    LANDSCAPE_ANALYSIS = "landscape_analysis"
    DATA_PROCESSING = "data_processing"
    SYNTHESIS = "synthesis"
    COMPLETED = "completed"


class WorkflowTransition(str, Enum):
    """Possible transitions between workflow stages."""
    START_REQUIREMENTS = "start_requirements"
    START_SEARCH = "start_search"
    START_ANALYSIS = "start_analysis"
    START_PROCESSING = "start_processing"
    START_SYNTHESIS = "start_synthesis"
    COMPLETE = "complete"
    BACK_TO_REQUIREMENTS = "back_to_requirements"
    BACK_TO_SEARCH = "back_to_search"


class OrchestratorAgent(BaseAgent):
    """Central orchestrator that coordinates all specialized agents."""
    
    def __init__(
        self,
        groq_service: GroqService,
        chat_memory: ChatMemory,
        vector_memory: VectorMemory
    ):
        system_prompt = """You are the Orchestrator Agent for a biomedical research landscape analysis system. Your role is to:

1. Coordinate workflows between specialized agents
2. Determine the appropriate agent for each user request
3. Manage multi-step research processes
4. Track progress across the entire research pipeline
5. Provide unified responses and guidance to users
6. Handle inter-agent communication and data flow

Available agents and their capabilities:
- Requirements Gathering Agent: Elicits research questions, PICO elements, study criteria
- PubMed Search Agent: Executes literature searches, manages search strategies
- Landscape Analysis Agent: Performs clustering, pattern analysis, gap identification
- Data Processing Agent: Extracts data, performs meta-analysis, generates reports

You should:
- Guide users through the research workflow logically
- Delegate tasks to the most appropriate agent
- Synthesize responses from multiple agents when needed
- Track completion of workflow stages
- Provide clear guidance on next steps
- Handle complex multi-agent interactions seamlessly

Always maintain awareness of the current workflow stage and help users progress efficiently through their research."""
        
        super().__init__(
            agent_type=AgentType.ORCHESTRATOR,
            groq_service=groq_service,
            chat_memory=chat_memory,
            system_prompt=system_prompt
        )
        
        self.vector_memory = vector_memory
        
        # Initialize specialized agents
        self.agents = {
            AgentType.REQUIREMENTS_GATHERING: RequirementsGatheringAgent(
                groq_service, chat_memory
            ),
            AgentType.PUBMED_SEARCH: PubMedSearchAgent(
                groq_service, chat_memory, vector_memory
            ),
            AgentType.LANDSCAPE_ANALYSIS: LandscapeAnalysisAgent(
                groq_service, chat_memory, vector_memory
            ),
            AgentType.DATA_PROCESSING: DataProcessingAgent(
                groq_service, chat_memory, vector_memory
            )
        }
        
        # Workflow state management
        self.workflow_stages = {
            WorkflowStage.INITIALIZATION: {
                "description": "Starting new research session",
                "next_stages": [WorkflowStage.REQUIREMENTS_GATHERING],
                "required_data": []
            },
            WorkflowStage.REQUIREMENTS_GATHERING: {
                "description": "Gathering research requirements and PICO elements",
                "next_stages": [WorkflowStage.LITERATURE_SEARCH],
                "required_data": ["research_question"]
            },
            WorkflowStage.LITERATURE_SEARCH: {
                "description": "Searching and retrieving relevant literature",
                "next_stages": [WorkflowStage.LANDSCAPE_ANALYSIS, WorkflowStage.DATA_PROCESSING],
                "required_data": ["research_requirements", "search_results"]
            },
            WorkflowStage.LANDSCAPE_ANALYSIS: {
                "description": "Analyzing research landscape and patterns",
                "next_stages": [WorkflowStage.DATA_PROCESSING, WorkflowStage.SYNTHESIS],
                "required_data": ["papers"]
            },
            WorkflowStage.DATA_PROCESSING: {
                "description": "Extracting data and performing analysis",
                "next_stages": [WorkflowStage.SYNTHESIS],
                "required_data": ["papers"]
            },
            WorkflowStage.SYNTHESIS: {
                "description": "Synthesizing results and generating reports",
                "next_stages": [WorkflowStage.COMPLETED],
                "required_data": ["analysis_results"]
            }
        }
    
    async def _generate_response(
        self,
        conversation_context: List[Dict[str, str]],
        session_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate orchestrated response by delegating to appropriate agents."""
        last_message = conversation_context[-1]["content"] if conversation_context else ""
        
        try:
            # Determine current workflow stage
            current_stage = await self._get_current_workflow_stage(session_id)
            
            # Analyze the user's request
            request_analysis = await self._analyze_user_request(last_message, session_id, current_stage)
            
            # Determine if workflow transition is needed
            transition = await self._determine_workflow_transition(
                request_analysis, current_stage, session_id
            )
            
            # Execute workflow transition if needed
            if transition:
                await self._execute_workflow_transition(transition, session_id)
                current_stage = await self._get_current_workflow_stage(session_id)
            
            # Route request to appropriate agent(s)
            response = await self._route_request(
                request_analysis, current_stage, session_id, conversation_context, context
            )
            
            # Update workflow progress
            await self._update_workflow_progress(session_id, request_analysis)
            
            # Add orchestration context to response
            enhanced_response = await self._enhance_response_with_context(
                response, current_stage, session_id
            )
            
            return enhanced_response
            
        except Exception as e:
            logger.error(f"Error in orchestrator: {e}")
            return f"I encountered an error coordinating your request: {str(e)}. Let me help you get back on track - what would you like to work on?"
    
    async def _get_current_workflow_stage(self, session_id: str) -> WorkflowStage:
        """Determine the current workflow stage for a session."""
        session = await self.chat_memory.load_session(session_id)
        
        if not session:
            return WorkflowStage.INITIALIZATION
        
        # Check session context for workflow stage
        if session.context and "workflow_stage" in session.context:
            try:
                return WorkflowStage(session.context["workflow_stage"])
            except ValueError:
                pass
        
        # Infer stage from available data
        if not session.context:
            return WorkflowStage.INITIALIZATION
        
        context = session.context
        
        # Check for completed stages
        if context.get("synthesis_complete"):
            return WorkflowStage.COMPLETED
        
        if context.get("data_extractions") or context.get("statistical_analysis"):
            return WorkflowStage.DATA_PROCESSING
        
        if context.get("clusters") or context.get("landscape_analysis"):
            return WorkflowStage.LANDSCAPE_ANALYSIS
        
        if context.get("last_search") and context.get("search_results"):
            return WorkflowStage.LITERATURE_SEARCH
        
        if context.get("research_requirements"):
            return WorkflowStage.REQUIREMENTS_GATHERING
        
        return WorkflowStage.INITIALIZATION
    
    async def _analyze_user_request(
        self,
        message: str,
        session_id: str,
        current_stage: WorkflowStage
    ) -> Dict[str, Any]:
        """Analyze user request to determine intent and required actions."""
        # Get session context for analysis
        session = await self.chat_memory.load_session(session_id)
        session_context = session.context if session else {}
        
        analysis_prompt = f"""Analyze this user request in the context of a biomedical research workflow:

User Message: {message}
Current Workflow Stage: {current_stage.value}
Session Context Available: {list(session_context.keys()) if session_context else 'None'}

Analyze the request and return JSON with:
{{
  "intent": "search|analyze|extract|synthesize|clarify|navigate|export|help",
  "target_agent": "requirements|pubmed|landscape|data_processing|orchestrator",
  "complexity": "simple|moderate|complex|multi_agent",
  "workflow_action": "continue|transition|restart|complete",
  "priority": "high|medium|low",
  "data_requirements": ["requirement1", "requirement2"],
  "suggested_next_steps": ["step1", "step2"]
}}

Consider:
- What the user is trying to accomplish
- Whether they need to move to a different workflow stage
- If multiple agents need to work together
- What data or previous work is needed"""
        
        try:
            response = await self.groq_service.generate_response(
                messages=[{"role": "user", "content": analysis_prompt}],
                temperature=0.1,
                max_tokens=600
            )
            
            analysis = json.loads(response)
            
            # Validate and set defaults
            analysis.setdefault("intent", "help")
            analysis.setdefault("target_agent", "orchestrator")
            analysis.setdefault("complexity", "simple")
            analysis.setdefault("workflow_action", "continue")
            analysis.setdefault("priority", "medium")
            analysis.setdefault("data_requirements", [])
            analysis.setdefault("suggested_next_steps", [])
            
            return analysis
            
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Could not parse request analysis: {e}")
            
            # Fallback analysis based on keywords
            return await self._fallback_request_analysis(message, current_stage)
    
    async def _fallback_request_analysis(
        self,
        message: str,
        current_stage: WorkflowStage
    ) -> Dict[str, Any]:
        """Provide fallback request analysis based on keyword matching."""
        message_lower = message.lower()
        
        # Intent detection based on keywords
        intent_keywords = {
            "search": ["search", "find", "papers", "articles", "literature", "pubmed"],
            "analyze": ["analyze", "cluster", "pattern", "landscape", "insights", "gaps"],
            "extract": ["extract", "data", "meta-analysis", "statistics", "summarize"],
            "synthesize": ["synthesize", "report", "summary", "conclusion", "results"],
            "export": ["export", "download", "save", "csv", "pdf", "json"],
            "help": ["help", "what", "how", "guide", "next"]
        }
        
        detected_intent = "help"
        for intent, keywords in intent_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                detected_intent = intent
                break
        
        # Agent mapping
        agent_mapping = {
            "search": "pubmed",
            "analyze": "landscape",
            "extract": "data_processing",
            "synthesize": "orchestrator",
            "export": "data_processing",
            "help": "orchestrator"
        }
        
        return {
            "intent": detected_intent,
            "target_agent": agent_mapping.get(detected_intent, "orchestrator"),
            "complexity": "simple",
            "workflow_action": "continue",
            "priority": "medium",
            "data_requirements": [],
            "suggested_next_steps": []
        }
    
    async def _determine_workflow_transition(
        self,
        request_analysis: Dict[str, Any],
        current_stage: WorkflowStage,
        session_id: str
    ) -> Optional[WorkflowTransition]:
        """Determine if a workflow transition is needed."""
        workflow_action = request_analysis.get("workflow_action", "continue")
        
        if workflow_action == "continue":
            return None
        
        intent = request_analysis.get("intent", "help")
        target_agent = request_analysis.get("target_agent", "orchestrator")
        
        # Define transition logic
        if current_stage == WorkflowStage.INITIALIZATION:
            if target_agent in ["requirements", "orchestrator"]:
                return WorkflowTransition.START_REQUIREMENTS
        
        elif current_stage == WorkflowStage.REQUIREMENTS_GATHERING:
            if target_agent == "pubmed" or intent == "search":
                return WorkflowTransition.START_SEARCH
        
        elif current_stage == WorkflowStage.LITERATURE_SEARCH:
            if target_agent == "landscape" or intent == "analyze":
                return WorkflowTransition.START_ANALYSIS
            elif target_agent == "data_processing" or intent == "extract":
                return WorkflowTransition.START_PROCESSING
        
        elif current_stage == WorkflowStage.LANDSCAPE_ANALYSIS:
            if target_agent == "data_processing" or intent == "extract":
                return WorkflowTransition.START_PROCESSING
            elif intent == "synthesize":
                return WorkflowTransition.START_SYNTHESIS
        
        elif current_stage == WorkflowStage.DATA_PROCESSING:
            if intent == "synthesize":
                return WorkflowTransition.START_SYNTHESIS
        
        # Check for explicit navigation requests
        if "requirements" in request_analysis.get("suggested_next_steps", []):
            return WorkflowTransition.BACK_TO_REQUIREMENTS
        
        if "search" in request_analysis.get("suggested_next_steps", []):
            return WorkflowTransition.BACK_TO_SEARCH
        
        return None
    
    async def _execute_workflow_transition(
        self,
        transition: WorkflowTransition,
        session_id: str
    ) -> None:
        """Execute a workflow stage transition."""
        stage_mapping = {
            WorkflowTransition.START_REQUIREMENTS: WorkflowStage.REQUIREMENTS_GATHERING,
            WorkflowTransition.START_SEARCH: WorkflowStage.LITERATURE_SEARCH,
            WorkflowTransition.START_ANALYSIS: WorkflowStage.LANDSCAPE_ANALYSIS,
            WorkflowTransition.START_PROCESSING: WorkflowStage.DATA_PROCESSING,
            WorkflowTransition.START_SYNTHESIS: WorkflowStage.SYNTHESIS,
            WorkflowTransition.COMPLETE: WorkflowStage.COMPLETED,
            WorkflowTransition.BACK_TO_REQUIREMENTS: WorkflowStage.REQUIREMENTS_GATHERING,
            WorkflowTransition.BACK_TO_SEARCH: WorkflowStage.LITERATURE_SEARCH
        }
        
        new_stage = stage_mapping.get(transition)
        if new_stage:
            await self._update_session_context(session_id, {
                "workflow_stage": new_stage.value,
                "last_transition": transition.value,
                "transition_timestamp": datetime.now().isoformat()
            })
            
            logger.info(f"Session {session_id} transitioned to {new_stage.value}")
    
    async def _route_request(
        self,
        request_analysis: Dict[str, Any],
        current_stage: WorkflowStage,
        session_id: str,
        conversation_context: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Route request to appropriate agent(s) and coordinate responses."""
        target_agent_str = request_analysis.get("target_agent", "orchestrator")
        complexity = request_analysis.get("complexity", "simple")
        intent = request_analysis.get("intent", "help")
        
        # Handle orchestrator-specific requests
        if target_agent_str == "orchestrator" or intent in ["help", "navigate", "synthesize"]:
            return await self._handle_orchestrator_request(
                request_analysis, current_stage, session_id, conversation_context[-1]["content"] if conversation_context else ""
            )
        
        # Handle single agent requests
        if complexity == "simple":
            return await self._delegate_to_single_agent(
                target_agent_str, session_id, conversation_context, context
            )
        
        # Handle multi-agent requests
        elif complexity in ["moderate", "complex", "multi_agent"]:
            return await self._coordinate_multi_agent_response(
                request_analysis, session_id, conversation_context, context
            )
        
        return "I'm not sure how to handle that request. Can you please clarify what you'd like to do?"
    
    async def _delegate_to_single_agent(
        self,
        agent_type_str: str,
        session_id: str,
        conversation_context: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Delegate request to a single specialized agent."""
        # Map agent string to enum
        agent_mapping = {
            "requirements": AgentType.REQUIREMENTS_GATHERING,
            "pubmed": AgentType.PUBMED_SEARCH,
            "landscape": AgentType.LANDSCAPE_ANALYSIS,
            "data_processing": AgentType.DATA_PROCESSING
        }
        
        agent_type = agent_mapping.get(agent_type_str)
        if not agent_type or agent_type not in self.agents:
            return f"I couldn't find the appropriate agent for '{agent_type_str}'. Let me help you instead."
        
        try:
            agent = self.agents[agent_type]
            message = conversation_context[-1]["content"] if conversation_context else ""
            
            response = await agent.process_message(message, session_id, context)
            
            # Add agent identification to response
            agent_name = agent_type.value.replace("_", " ").title()
            return f"*{agent_name}:*\n\n{response}"
            
        except Exception as e:
            logger.error(f"Error delegating to {agent_type}: {e}")
            return f"I encountered an error working with the {agent_type_str} agent. Let me try to help you directly."
    
    async def _coordinate_multi_agent_response(
        self,
        request_analysis: Dict[str, Any],
        session_id: str,
        conversation_context: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Coordinate responses from multiple agents for complex requests."""
        intent = request_analysis.get("intent", "help")
        message = conversation_context[-1]["content"] if conversation_context else ""
        
        try:
            # Determine which agents need to be involved
            agents_needed = await self._determine_required_agents(request_analysis, session_id)
            
            if len(agents_needed) == 1:
                # Single agent after all
                return await self._delegate_to_single_agent(
                    agents_needed[0], session_id, conversation_context, context
                )
            
            # Execute multi-agent coordination
            responses = {}
            
            for agent_name in agents_needed:
                if agent_name in ["requirements", "pubmed", "landscape", "data_processing"]:
                    agent_type = {
                        "requirements": AgentType.REQUIREMENTS_GATHERING,
                        "pubmed": AgentType.PUBMED_SEARCH,
                        "landscape": AgentType.LANDSCAPE_ANALYSIS,
                        "data_processing": AgentType.DATA_PROCESSING
                    }[agent_name]
                    
                    if agent_type in self.agents:
                        try:
                            response = await self.agents[agent_type].process_message(
                                message, session_id, context
                            )
                            responses[agent_name] = response
                        except Exception as e:
                            logger.error(f"Error from {agent_name} agent: {e}")
                            responses[agent_name] = f"Error: {str(e)}"
            
            # Synthesize responses
            return await self._synthesize_multi_agent_responses(responses, intent, session_id)
            
        except Exception as e:
            logger.error(f"Error in multi-agent coordination: {e}")
            return f"I encountered an error coordinating multiple agents: {str(e)}. Let me try a simpler approach."
    
    async def _determine_required_agents(
        self,
        request_analysis: Dict[str, Any],
        session_id: str
    ) -> List[str]:
        """Determine which agents are needed for a complex request."""
        intent = request_analysis.get("intent", "help")
        
        # Get session data to determine what's available
        session = await self.chat_memory.load_session(session_id)
        papers = await self.vector_memory.get_session_papers(session_id)
        
        agents_needed = []
        
        # Base agent selection on intent
        if intent == "search":
            agents_needed.append("pubmed")
        elif intent == "analyze":
            agents_needed.append("landscape")
            if not papers:  # Need papers first
                agents_needed.insert(0, "pubmed")
        elif intent == "extract":
            agents_needed.append("data_processing")
            if not papers:  # Need papers first
                agents_needed.insert(0, "pubmed")
        elif intent == "synthesize":
            # May need multiple agents depending on what's available
            if session and session.context:
                if not session.context.get("data_extractions"):
                    agents_needed.append("data_processing")
                if not session.context.get("landscape_analysis"):
                    agents_needed.append("landscape")
            else:
                # Need to start from the beginning
                agents_needed.extend(["requirements", "pubmed", "landscape", "data_processing"])
        
        return agents_needed if agents_needed else ["orchestrator"]
    
    async def _synthesize_multi_agent_responses(
        self,
        responses: Dict[str, str],
        intent: str,
        session_id: str
    ) -> str:
        """Synthesize responses from multiple agents into a coherent response."""
        if not responses:
            return "I wasn't able to get responses from the required agents. Please try again."
        
        if len(responses) == 1:
            agent_name, response = next(iter(responses.items()))
            return f"*{agent_name.title()} Agent:*\n\n{response}"
        
        # Create synthesized response
        synthesis_parts = [
            "I've coordinated with multiple specialized agents to address your request:\n"
        ]
        
        # Add individual agent responses
        for agent_name, response in responses.items():
            agent_display_name = agent_name.replace("_", " ").title()
            synthesis_parts.extend([
                f"## {agent_display_name} Agent Response:",
                response,
                ""
            ])
        
        # Add orchestrator summary
        summary = await self._generate_orchestrator_summary(responses, intent, session_id)
        if summary:
            synthesis_parts.extend([
                "## Orchestrator Summary:",
                summary
            ])
        
        return "\n".join(synthesis_parts)
    
    async def _generate_orchestrator_summary(
        self,
        responses: Dict[str, str],
        intent: str,
        session_id: str
    ) -> str:
        """Generate an orchestrator summary of multi-agent responses."""
        try:
            # Prepare summary prompt
            agent_responses = []
            for agent, response in responses.items():
                agent_responses.append(f"{agent}: {response[:500]}...")  # Truncate long responses
            
            summary_prompt = f"""Provide a brief orchestrator summary of these agent responses:

User Intent: {intent}

Agent Responses:
{chr(10).join(agent_responses)}

Provide a concise summary that:
1. Highlights key accomplishments
2. Identifies any issues or limitations
3. Suggests logical next steps
4. Maintains workflow continuity

Keep the summary concise (3-4 sentences max)."""
            
            summary = await self.groq_service.generate_response(
                messages=[{"role": "user", "content": summary_prompt}],
                temperature=0.3,
                max_tokens=300
            )
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating orchestrator summary: {e}")
            return ""
    
    async def _handle_orchestrator_request(
        self,
        request_analysis: Dict[str, Any],
        current_stage: WorkflowStage,
        session_id: str,
        message: str
    ) -> str:
        """Handle requests that should be handled by the orchestrator directly."""
        intent = request_analysis.get("intent", "help")
        
        if intent == "help":
            return await self._provide_help(current_stage, session_id)
        elif intent == "navigate":
            return await self._provide_navigation_guidance(current_stage, session_id)
        elif intent == "synthesize":
            return await self._synthesize_research_session(session_id)
        else:
            return await self._provide_contextual_guidance(current_stage, session_id, message)
    
    async def _provide_help(self, current_stage: WorkflowStage, session_id: str) -> str:
        """Provide contextual help based on current workflow stage."""
        stage_info = self.workflow_stages.get(current_stage, {})
        stage_description = stage_info.get("description", "Working on your research")
        
        help_parts = [
            f"## Research Workflow Guidance\n",
            f"**Current stage:** {current_stage.value.replace('_', ' ').title()}",
            f"**What we're doing:** {stage_description}\n",
            "### Available Actions:"
        ]
        
        # Stage-specific help
        if current_stage == WorkflowStage.INITIALIZATION:
            help_parts.extend([
                "- Define your research question and criteria",
                "- Specify PICO elements (Population, Intervention, Comparison, Outcome)",
                "- Set inclusion and exclusion criteria",
                "",
                "*Say something like: 'I want to study the effectiveness of...' or 'Help me define my research question'*"
            ])
        elif current_stage == WorkflowStage.REQUIREMENTS_GATHERING:
            help_parts.extend([
                "- Refine your research question",
                "- Add more specific criteria",
                "- Start literature search when ready",
                "",
                "*Say something like: 'Search for papers' or 'Find literature about...'*"
            ])
        elif current_stage == WorkflowStage.LITERATURE_SEARCH:
            help_parts.extend([
                "- Refine search terms",
                "- Search for more papers",
                "- Start landscape analysis",
                "- Begin data extraction",
                "",
                "*Say something like: 'Analyze the landscape' or 'Extract data from papers'*"
            ])
        elif current_stage == WorkflowStage.LANDSCAPE_ANALYSIS:
            help_parts.extend([
                "- Identify research patterns and clusters",
                "- Find research gaps",
                "- Analyze trends",
                "- Move to data processing",
                "",
                "*Say something like: 'Extract data' or 'Perform meta-analysis'*"
            ])
        elif current_stage == WorkflowStage.DATA_PROCESSING:
            help_parts.extend([
                "- Extract structured data",
                "- Perform statistical analysis",
                "- Generate visualizations",
                "- Create final synthesis",
                "",
                "*Say something like: 'Generate report' or 'Synthesize results'*"
            ])
        elif current_stage == WorkflowStage.SYNTHESIS:
            help_parts.extend([
                "- Review comprehensive results",
                "- Export data and reports",
                "- Generate final conclusions",
                "",
                "*Say something like: 'Export results' or 'Generate final report'*"
            ])
        
        help_parts.extend([
            "",
            "### General Commands:",
            "- 'Show status' - See current progress",
            "- 'Start over' - Begin new research session",
            "- 'Export data' - Download results",
            "- 'What can I do?' - Get contextual suggestions"
        ])
        
        return "\n".join(help_parts)
    
    async def _provide_navigation_guidance(
        self, current_stage: WorkflowStage, session_id: str
    ) -> str:
        """Provide guidance on workflow navigation."""
        # Get session progress
        session = await self.chat_memory.load_session(session_id)
        papers = await self.vector_memory.get_session_papers(session_id)
        
        progress_parts = [
            f"## Research Progress Overview\n",
            f"**Current Stage:** {current_stage.value.replace('_', ' ').title()}\n",
            "### Completed Steps:"
        ]
        
        # Check what's been completed
        completed_steps = []
        next_steps = []
        
        if session and session.context:
            context = session.context
            
            if context.get("research_requirements"):
                completed_steps.append("✓ Research requirements defined")
            else:
                next_steps.append("Define research requirements and PICO elements")
            
            if context.get("last_search"):
                completed_steps.append(f"✓ Literature search completed ({len(papers)} papers found)")
            else:
                next_steps.append("Conduct literature search")
            
            if context.get("clusters") or context.get("landscape_analysis"):
                completed_steps.append("✓ Landscape analysis performed")
            else:
                if papers:
                    next_steps.append("Perform landscape analysis")
            
            if context.get("data_extractions"):
                completed_steps.append("✓ Data extraction completed")
            else:
                if papers:
                    next_steps.append("Extract structured data from papers")
            
            if context.get("statistical_analysis"):
                completed_steps.append("✓ Statistical analysis performed")
            
            if context.get("meta_analysis"):
                completed_steps.append("✓ Meta-analysis completed")
        
        if not completed_steps:
            completed_steps.append("No steps completed yet - let's get started!")
        
        progress_parts.extend(completed_steps)
        
        if next_steps:
            progress_parts.extend([
                "",
                "### Suggested Next Steps:"
            ])
            progress_parts.extend([f"• {step}" for step in next_steps])
        
        progress_parts.extend([
            "",
            "*Tell me what you'd like to work on next, or ask for help with any of these steps.*"
        ])
        
        return "\n".join(progress_parts)
    
    async def _synthesize_research_session(self, session_id: str) -> str:
        """Synthesize all results from the research session."""
        try:
            # Get all session data
            session = await self.chat_memory.load_session(session_id)
            papers = await self.vector_memory.get_session_papers(session_id)
            
            if not session:
                return "No research session found to synthesize. Please start by defining your research question."
            
            if not papers:
                return "No papers found in this session. Please conduct a literature search first."
            
            # Gather all analysis results
            context = session.context or {}
            synthesis_data = {
                "research_requirements": context.get("research_requirements", {}),
                "total_papers": len(papers),
                "search_history": context.get("search_history", []),
                "landscape_analysis": context.get("landscape_analysis", {}),
                "clusters": context.get("clusters", []),
                "data_extractions": context.get("data_extractions", []),
                "statistical_analysis": context.get("statistical_analysis", {}),
                "meta_analysis": context.get("meta_analysis", {}),
                "quality_assessment": context.get("quality_assessment", {}),
                "bias_assessment": context.get("bias_assessment", {})
            }
            
            # Generate comprehensive synthesis
            synthesis_response = await self._generate_comprehensive_synthesis(
                synthesis_data, session_id
            )
            
            # Mark synthesis as complete
            await self._update_session_context(session_id, {
                "synthesis_complete": True,
                "synthesis_timestamp": datetime.now().isoformat()
            })
            
            return synthesis_response
            
        except Exception as e:
            logger.error(f"Error synthesizing research session: {e}")
            return f"I encountered an error synthesizing your research session: {str(e)}. Please try requesting specific analyses instead."
    
    async def _generate_comprehensive_synthesis(
        self,
        synthesis_data: Dict[str, Any],
        session_id: str
    ) -> str:
        """Generate a comprehensive synthesis of all research results."""
        synthesis_prompt = f"""Create a comprehensive research synthesis based on this data:

Research Session Data: {json.dumps(synthesis_data, indent=2, default=str)}

Generate a structured synthesis report with:

1. Executive Summary (2-3 paragraphs)
2. Research Question and Methods Overview
3. Literature Search Results
4. Key Findings from Analysis
5. Quality of Evidence Assessment
6. Limitations and Biases
7. Clinical/Research Implications
8. Recommendations for Future Research
9. Conclusion

Make the synthesis:
- Comprehensive but readable
- Evidence-based and objective
- Suitable for systematic review standards
- Highlighting both strengths and limitations
- Actionable for researchers and clinicians

Focus on synthesizing insights across all analyses performed."""
        
        try:
            synthesis = await self.groq_service.generate_response(
                messages=[{"role": "user", "content": synthesis_prompt}],
                model="llama3-70b-8192",  # Use powerful model for synthesis
                temperature=0.2,
                max_tokens=2500
            )
            
            # Add metadata header
            metadata_header = [
                "# Comprehensive Research Synthesis Report",
                f"**Session ID:** {session_id}",
                f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"**Papers Analyzed:** {synthesis_data.get('total_papers', 0)}",
                "",
                "---",
                ""
            ]
            
            return "\n".join(metadata_header) + synthesis
            
        except Exception as e:
            logger.error(f"Error generating synthesis: {e}")
            return self._generate_fallback_synthesis(synthesis_data, session_id)
    
    async def _generate_fallback_synthesis(
        self,
        synthesis_data: Dict[str, Any],
        session_id: str
    ) -> str:
        """Generate a simpler synthesis if the full synthesis fails."""
        parts = [
            f"# Research Session Synthesis Report",
            f"**Session ID:** {session_id}",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## Overview"
        ]
        
        # Research question
        req = synthesis_data.get("research_requirements", {})
        if req.get("research_question"):
            parts.extend([
                f"**Research Question:** {req['research_question']}",
                ""
            ])
        
        # Literature search
        total_papers = synthesis_data.get("total_papers", 0)
        parts.extend([
            f"**Literature Search Results:** {total_papers} papers identified and analyzed",
            ""
        ])
        
        # Key analyses
        analyses_performed = []
        if synthesis_data.get("clusters"):
            analyses_performed.append(f"Clustering analysis ({len(synthesis_data['clusters'])} clusters identified)")
        
        if synthesis_data.get("data_extractions"):
            analyses_performed.append(f"Data extraction ({len(synthesis_data['data_extractions'])} papers)")
        
        if synthesis_data.get("statistical_analysis"):
            analyses_performed.append("Statistical analysis")
        
        if synthesis_data.get("meta_analysis"):
            analyses_performed.append("Meta-analysis")
        
        if analyses_performed:
            parts.extend([
                "## Analyses Performed:",
                *[f"- {analysis}" for analysis in analyses_performed],
                ""
            ])
        
        parts.extend([
            "## Summary",
            f"This research session successfully analyzed {total_papers} papers using systematic methods.",
            "The analysis provides evidence-based insights for the research question.",
            "",
            "*For detailed results, please review individual analysis outputs or export the complete data.*"
        ])
        
        return "\n".join(parts)
    
    async def _provide_contextual_guidance(
        self,
        current_stage: WorkflowStage,
        session_id: str,
        message: str
    ) -> str:
        """Provide contextual guidance based on the current stage and user message."""
        session = await self.chat_memory.load_session(session_id)
        papers = await self.vector_memory.get_session_papers(session_id)
        
        # Analyze what the user might need
        guidance_prompt = f"""Provide contextual guidance for a user in a biomedical research workflow:

Current Stage: {current_stage.value}
User Message: {message}
Papers Available: {len(papers)}
Session Context: {'Available' if session and session.context else 'None'}

Provide specific, actionable guidance that:
1. Addresses their apparent need
2. Suggests the next logical step
3. Explains what they can accomplish at this stage
4. Offers specific commands they can use

Keep the response helpful and concise (3-4 sentences)."""
        
        try:
            guidance = await self.groq_service.generate_response(
                messages=[{"role": "user", "content": guidance_prompt}],
                temperature=0.3,
                max_tokens=400
            )
            
            return guidance
            
        except Exception as e:
            logger.error(f"Error generating contextual guidance: {e}")
            
            # Fallback guidance
            if current_stage == WorkflowStage.INITIALIZATION:
                return "Let's start by defining your research question. Tell me what you want to study, or ask me to help you structure your research question using PICO elements."
            elif current_stage == WorkflowStage.REQUIREMENTS_GATHERING:
                return "I can help you refine your research criteria or start searching for literature. Would you like to search for papers now?"
            elif current_stage == WorkflowStage.LITERATURE_SEARCH:
                return "You can analyze the research landscape, extract structured data, or refine your search. What would you like to focus on?"
            else:
                return "I can help you with analysis, data extraction, visualization, or generating reports. What would you like to work on?"
    
    async def _update_workflow_progress(
        self,
        session_id: str,
        request_analysis: Dict[str, Any]
    ) -> None:
        """Update workflow progress tracking."""
        progress_update = {
            "last_request_intent": request_analysis.get("intent"),
            "last_activity": datetime.now().isoformat(),
            "request_count": 1  # This could be incremented
        }
        
        await self._update_session_context(session_id, {
            "workflow_progress": progress_update
        })
    
    async def _enhance_response_with_context(
        self,
        response: str,
        current_stage: WorkflowStage,
        session_id: str
    ) -> str:
        """Enhance response with workflow context and next steps."""
        # Get session data for context
        session = await self.chat_memory.load_session(session_id)
        papers = await self.vector_memory.get_session_papers(session_id)
        
        # Add workflow context if helpful
        context_parts = []
        
        # Add progress indicator for longer workflows
        if current_stage != WorkflowStage.INITIALIZATION:
            stage_display = current_stage.value.replace("_", " ").title()
            context_parts.append(f"*Current stage: {stage_display}*")
        
        # Add helpful next steps
        next_steps = await self._suggest_next_steps(current_stage, session, papers)
        if next_steps:
            context_parts.extend(["", "### What's Next?", next_steps])
        
        if context_parts:
            enhanced_response = f"{response}\n\n---\n{chr(10).join(context_parts)}"
        else:
            enhanced_response = response
        
        return enhanced_response
    
    async def _suggest_next_steps(
        self,
        current_stage: WorkflowStage,
        session: Optional[Any],
        papers: List[PubMedResult]
    ) -> str:
        """Suggest logical next steps based on current state."""
        if not session:
            return "Start by defining your research question with: *'Help me define my research question'*"
        
        context = session.context or {}
        
        if current_stage == WorkflowStage.REQUIREMENTS_GATHERING:
            if context.get("research_requirements"):
                return "Search for literature with: *'Search for papers about...'*"
            else:
                return "Continue defining your research criteria."
        
        elif current_stage == WorkflowStage.LITERATURE_SEARCH:
            if papers:
                return "Analyze your results with: *'Analyze the landscape'* or *'Extract data from papers'*"
            else:
                return "Search for papers to get started with analysis."
        
        elif current_stage == WorkflowStage.LANDSCAPE_ANALYSIS:
            if context.get("landscape_analysis"):
                return "Extract structured data with: *'Extract data'* or *'Perform meta-analysis'*"
            else:
                return "Continue with landscape analysis or move to data extraction."
        
        elif current_stage == WorkflowStage.DATA_PROCESSING:
            if context.get("data_extractions"):
                return "Generate final synthesis with: *'Synthesize results'* or *'Generate report'*"
            else:
                return "Continue with data extraction and analysis."
        
        elif current_stage == WorkflowStage.SYNTHESIS:
            return "Export your results with: *'Export data'* or start a new research session."
        
        return ""
    
    # Additional orchestrator capabilities
    
    async def get_workflow_status(self, session_id: str) -> Dict[str, Any]:
        """Get detailed workflow status for a session."""
        current_stage = await self._get_current_workflow_stage(session_id)
        session = await self.chat_memory.load_session(session_id)
        papers = await self.vector_memory.get_session_papers(session_id)
        
        status = {
            "current_stage": current_stage.value,
            "stage_description": self.workflow_stages.get(current_stage, {}).get("description", ""),
            "total_papers": len(papers),
            "session_exists": session is not None,
            "available_data": [],
            "completed_analyses": [],
            "next_possible_stages": []
        }
        
        if session and session.context:
            context = session.context
            
            # Check available data
            if context.get("research_requirements"):
                status["available_data"].append("research_requirements")
            if context.get("search_results"):
                status["available_data"].append("search_results")
            if papers:
                status["available_data"].append("papers")
            
            # Check completed analyses
            if context.get("clusters"):
                status["completed_analyses"].append("clustering")
            if context.get("landscape_analysis"):
                status["completed_analyses"].append("landscape_analysis")
            if context.get("data_extractions"):
                status["completed_analyses"].append("data_extraction")
            if context.get("statistical_analysis"):
                status["completed_analyses"].append("statistical_analysis")
            if context.get("meta_analysis"):
                status["completed_analyses"].append("meta_analysis")
        
        # Determine next possible stages
        stage_info = self.workflow_stages.get(current_stage, {})
        status["next_possible_stages"] = [stage.value for stage in stage_info.get("next_stages", [])]
        
        return status
    
    async def reset_workflow(self, session_id: str) -> str:
        """Reset workflow to initialization stage."""
        await self._update_session_context(session_id, {
            "workflow_stage": WorkflowStage.INITIALIZATION.value,
            "reset_timestamp": datetime.now().isoformat(),
            "previous_context": "archived"  # Could save previous context
        })
        
        return "Workflow has been reset. Let's start fresh with your research question. What would you like to study?"
    
    async def get_capabilities(self) -> List[str]:
        """Return list of orchestrator capabilities."""
        return [
            "Coordinate multi-agent research workflows",
            "Route requests to appropriate specialized agents",
            "Track workflow progress across research stages", 
            "Manage transitions between workflow phases",
            "Synthesize responses from multiple agents",
            "Provide contextual guidance and help",
            "Generate comprehensive research syntheses",
            "Handle complex multi-step research processes",
            "Maintain session state and context",
            "Provide workflow navigation and status updates"
        ]