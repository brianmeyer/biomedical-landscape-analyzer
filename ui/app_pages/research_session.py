"""Research session management page with expert advisory system.

This module provides the main interface for research session management, including:
- Research session creation and overview
- Interactive input forms for research details (PICO elements)
- Expert advisory system with AI-powered refinement conversations
- Requirements display and manual editing capabilities
- Session analytics and export functionality

Key Features:
- Comprehensive input form with contextual help
- Real-time expert recommendations based on systematic review best practices
- Interactive conversation flow for requirement refinement
- Smart acceptance detection and automatic finalization
- Seamless transition to literature search workflow
"""

import streamlit as st
import requests
from datetime import datetime
from typing import Dict, Any, Optional

def show_page():
    """Show the research session management page."""
    
    # Compact header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("### 🎯 Research Session")
    with col2:
        if st.button("🆕 New Session", key="new_session_btn", use_container_width=True):
            # Reset session state for new session
            for key in ["research_session_data", "refinement_mode", "refinement_conversation", "live_requirements", "session_id"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()
    
    # Session overview or creation
    if st.session_state.research_session_data:
        show_session_overview()
    else:
        show_new_session_form()
    
    # Research requirements section (no extra divider)
    show_research_requirements()


def show_session_overview():
    """Show overview of current research session."""
    data = st.session_state.research_session_data
    
    # Compact overview in single row
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.write(f"**{data.get('title', 'Untitled Session')}**")
        if data.get('description'):
            st.caption(data['description'][:100] + "..." if len(data.get('description', '')) > 100 else data.get('description', ''))
        
        workflow_status = data.get('workflow_status', {})
        current_stage = workflow_status.get('current_stage', 'initialization')
        st.caption(f"Stage: {current_stage.replace('_', ' ').title()}")
    
    with col2:
        total_papers = workflow_status.get('total_papers', 0)
        papers_included = data.get('papers_included', 0)
        st.metric("Papers", f"{papers_included}/{total_papers}")
    
    with col3:
        if st.button("📊 Analytics", key="analytics_btn", use_container_width=True, help="View detailed analytics"):
            show_session_analytics()
        if st.button("💾 Export", key="export_btn", use_container_width=True, help="Export session data"):
            export_session_data()


def show_new_session_form():
    """Show form to create a new research session."""
    st.markdown("### Create New Research Session")
    
    with st.form("new_session_form"):
        title = st.text_input(
            "Research Title",
            placeholder="Enter a descriptive title for your research",
            help="This will help you identify your research session"
        )
        
        description = st.text_area(
            "Description (Optional)",
            placeholder="Provide more details about your research objectives",
            height=100
        )
        
        research_question = st.text_area(
            "Primary Research Question (Optional)",
            placeholder="What specific question are you trying to answer?",
            help="You can refine this later, but having a clear question helps focus your search",
            height=100
        )
        
        submitted = st.form_submit_button("Create Session", use_container_width=True)
        
        if submitted:
            create_research_session(title, description, research_question)


def show_research_requirements():
    """Show research requirements and PICO elements."""
    st.markdown("### Research Requirements")
    
    # Get existing requirements
    existing_req = {}
    if st.session_state.research_session_data:
        context = st.session_state.research_session_data.get('context', {})
        existing_req = context.get('research_requirements', {})
    
    # Initialize refinement state if not present
    if "refinement_mode" not in st.session_state:
        st.session_state.refinement_mode = False
    if "refinement_conversation" not in st.session_state:
        st.session_state.refinement_conversation = []
    if "refinement_stage" not in st.session_state:
        st.session_state.refinement_stage = "initial"
    
    # Show status information
    if existing_req:
        st.info("📋 Research requirements defined - ready for refinement or search")
    elif st.session_state.get('refinement_mode', False):
        st.info("🤖 Expert refinement mode active")
    elif st.session_state.get('editing_requirements', False):
        st.info("📝 Manual editing mode active")
    else:
        st.info("💡 Start by providing your research information below")
    
    # Show appropriate interface based on mode
    if st.session_state.get('refinement_mode', False):
        st.success("🤖 **REFINEMENT MODE ACTIVE**")
        show_requirements_refinement_chat(existing_req)
    elif st.session_state.get('editing_requirements', False):
        st.info("📝 **MANUAL EDITING MODE**") 
        show_requirements_form(existing_req)
    else:
        st.info("👁️ **DISPLAY MODE**")
        show_requirements_display(existing_req)


def show_requirements_display(requirements: Dict[str, Any]):
    """Display current research requirements."""
    if not requirements:
        # Show initial input form for research details
        show_initial_research_input()
        return
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if requirements.get('research_question'):
            st.markdown("#### Primary Research Question")
            st.write(requirements['research_question'])
        
        # PICO elements
        pico = requirements.get('pico_elements', {})
        if pico:
            st.markdown("#### PICO Elements")
            
            col1a, col1b = st.columns(2)
            with col1a:
                if pico.get('population'):
                    st.markdown("**Population:** " + pico['population'])
                if pico.get('intervention'):
                    st.markdown("**Intervention:** " + pico['intervention'])
            
            with col1b:
                if pico.get('comparison'):
                    st.markdown("**Comparison:** " + pico['comparison'])
                if pico.get('outcome'):
                    st.markdown("**Outcome:** " + pico['outcome'])
        
        # Study criteria
        if requirements.get('inclusion_criteria'):
            st.markdown("#### Inclusion Criteria")
            for criterion in requirements['inclusion_criteria']:
                st.write(f"• {criterion}")
        
        if requirements.get('exclusion_criteria'):
            st.markdown("#### Exclusion Criteria")
            for criterion in requirements['exclusion_criteria']:
                st.write(f"• {criterion}")
    
    with col2:
        if st.button("🤖 Refine with AI", key="refine_ai_btn", use_container_width=True):
            st.session_state.refinement_mode = True
            st.rerun()
            
        if st.button("✏️ Manual Edit", key="manual_edit_btn", use_container_width=True):
            st.session_state.editing_requirements = True
            st.rerun()
        
        if st.button("🔍 Search Now", key="search_now_btn", use_container_width=True, type="primary"):
            # Switch to search page
            st.session_state.current_page = "Literature Search"
            st.rerun()


def show_requirements_form(existing_req: Dict[str, Any]):
    """Show form to edit research requirements."""
    st.markdown("#### Edit Research Requirements")
    
    with st.form("requirements_form"):
        # Primary research question
        research_question = st.text_area(
            "Primary Research Question",
            value=existing_req.get('research_question', ''),
            placeholder="What specific question are you trying to answer?",
            height=100
        )
        
        # PICO elements
        st.markdown("##### PICO Elements")
        col1, col2 = st.columns(2)
        
        pico = existing_req.get('pico_elements', {})
        
        with col1:
            population = st.text_input(
                "Population",
                value=pico.get('population', ''),
                placeholder="Target population or participants"
            )
            
            intervention = st.text_input(
                "Intervention",
                value=pico.get('intervention', ''),
                placeholder="Intervention or exposure"
            )
        
        with col2:
            comparison = st.text_input(
                "Comparison",
                value=pico.get('comparison', ''),
                placeholder="Comparison or control group"
            )
            
            outcome = st.text_input(
                "Outcome",
                value=pico.get('outcome', ''),
                placeholder="Outcome or endpoint"
            )
        
        # Study criteria
        st.markdown("##### Study Selection Criteria")
        
        inclusion_criteria = st.text_area(
            "Inclusion Criteria (one per line)",
            value='\n'.join(existing_req.get('inclusion_criteria', [])),
            placeholder="Enter inclusion criteria, one per line",
            height=100
        )
        
        exclusion_criteria = st.text_area(
            "Exclusion Criteria (one per line)",
            value='\n'.join(existing_req.get('exclusion_criteria', [])),
            placeholder="Enter exclusion criteria, one per line",
            height=100
        )
        
        # Form buttons
        col1, col2 = st.columns(2)
        
        with col1:
            submitted = st.form_submit_button("Save Requirements", use_container_width=True)
        
        with col2:
            cancelled = st.form_submit_button("Cancel", use_container_width=True)
        
        if submitted:
            update_requirements({
                'research_question': research_question,
                'pico_elements': {
                    'population': population,
                    'intervention': intervention,
                    'comparison': comparison,
                    'outcome': outcome
                },
                'inclusion_criteria': [c.strip() for c in inclusion_criteria.split('\n') if c.strip()],
                'exclusion_criteria': [c.strip() for c in exclusion_criteria.split('\n') if c.strip()]
            })
        
        if cancelled:
            st.session_state.editing_requirements = False
            st.rerun()


def show_initial_research_input():
    """Show comprehensive input form for research details before expert analysis.
    
    This form collects PICO elements and additional context to provide the expert
    advisory system with sufficient information for meaningful recommendations:
    
    - Research Question/Topic (required): The main research question or topic
    - Population of Interest (optional): Target population or participants  
    - Intervention/Topic (optional): Treatment, intervention, or main focus
    - Outcome of Interest (optional): What will be measured or evaluated
    - Additional Context (optional): Any other relevant details or requirements
    
    Upon submission, the collected information is passed to the expert advisory
    system as additional context for generating tailored recommendations.
    """
    st.markdown("#### Research Information")
    st.info("Please provide some basic information about your research. The expert advisor will then help refine your requirements.")
    
    with st.form("initial_research_input"):
        # Research question
        research_question = st.text_area(
            "Research Question or Topic *",
            placeholder="What research question are you trying to answer? (e.g., 'Are antidepressants effective for treating depression in elderly patients?')",
            help="This can be a rough initial question - the expert will help refine it",
            height=100
        )
        
        # Population of interest
        population = st.text_input(
            "Population of Interest (Optional)",
            placeholder="Who are you studying? (e.g., 'elderly patients', 'children with ADHD', 'pregnant women')",
            help="The group or population you want to study"
        )
        
        # Intervention/Topic
        intervention = st.text_input(
            "Intervention or Main Topic (Optional)",
            placeholder="What intervention or topic? (e.g., 'cognitive behavioral therapy', 'COVID-19 vaccines', 'Mediterranean diet')",
            help="The treatment, intervention, or main focus of your research"
        )
        
        # Outcome of interest
        outcome = st.text_input(
            "Outcome of Interest (Optional)",
            placeholder="What outcome are you measuring? (e.g., 'depression scores', 'mortality', 'quality of life')",
            help="What you want to measure or evaluate"
        )
        
        # Additional context
        additional_context = st.text_area(
            "Additional Context (Optional)",
            placeholder="Any additional details, background, or specific requirements for your research...",
            height=80,
            help="Provide any other relevant information"
        )
        
        # Form buttons
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            submitted = st.form_submit_button("🧠 Get Expert Analysis", use_container_width=True, type="primary")
        
        if submitted:
            if not research_question.strip():
                st.error("Please provide at least a research question or topic.")
                return
            
            # Store the input information
            initial_info = {
                "research_question": research_question.strip(),
                "population": population.strip() if population else "",
                "intervention": intervention.strip() if intervention else "",
                "outcome": outcome.strip() if outcome else "",
                "additional_context": additional_context.strip() if additional_context else ""
            }
            
            st.session_state.initial_research_info = initial_info
            
            # Start refinement mode with this information
            st.session_state.refinement_mode = True
            st.success("✅ Starting expert analysis with your research information...")
            st.rerun()
    
    # Alternative manual entry option
    st.divider()
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📝 Skip to Manual Entry", key="skip_to_manual_btn", use_container_width=True):
            st.session_state.editing_requirements = True
            st.rerun()
    
    with col2:
        st.caption("Prefer to enter requirements manually without expert guidance")


def create_research_session(title: str, description: str, research_question: str):
    """Create a new research session."""
    if not title:
        st.error("Please provide a title for your research session.")
        return
    
    try:
        # Create session via API
        api_base_url = "http://localhost:8000"
        
        response = requests.post(
            f"{api_base_url}/api/research/sessions",
            json={
                "title": title,
                "description": description,
                "research_question": research_question
            }
        )
        
        if response.status_code == 200:
            st.success("Research session created successfully!")
            
            # Update session state with new session ID
            session_data = response.json()
            st.session_state.session_id = session_data["session_id"]
            st.session_state.research_session_data = session_data
            
            # If research question provided, update requirements
            if research_question:
                update_requirements({'research_question': research_question})
            
            st.rerun()
        else:
            st.error(f"Failed to create session: {response.text}")
    
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error creating session: {e}")


def update_requirements(requirements: Dict[str, Any]):
    """Update research requirements."""
    try:
        api_base_url = "http://localhost:8000"
        
        # Update session context
        response = requests.put(
            f"{api_base_url}/api/chat/sessions/{st.session_state.session_id}/context",
            json={"research_requirements": requirements}
        )
        
        if response.status_code == 200:
            st.success("Research requirements updated successfully!")
            st.session_state.editing_requirements = False
            
            # Reload session data
            load_session_data()
            st.rerun()
        else:
            st.error(f"Failed to update requirements: {response.text}")
    
    except Exception as e:
        st.error(f"Error updating requirements: {e}")


def show_session_analytics():
    """Show session analytics."""
    try:
        api_base_url = "http://localhost:8000"
        
        response = requests.get(f"{api_base_url}/api/research/sessions/{st.session_state.session_id}/analytics")
        
        if response.status_code == 200:
            analytics = response.json()
            
            # Display analytics in expandable section
            with st.expander("📊 Session Analytics", expanded=True):
                
                # Paper statistics
                paper_stats = analytics.get('paper_statistics', {})
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Papers", paper_stats.get('total', 0))
                with col2:
                    st.metric("Included", paper_stats.get('included', 0))
                with col3:
                    st.metric("Excluded", paper_stats.get('excluded', 0))
                with col4:
                    inclusion_rate = paper_stats.get('inclusion_rate', 0) * 100
                    st.metric("Inclusion Rate", f"{inclusion_rate:.1f}%")
                
                # Distributions
                distributions = analytics.get('distributions', {})
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Journal distribution
                    journals = distributions.get('journals', {})
                    if journals:
                        st.markdown("##### Top Journals")
                        for journal, count in list(journals.items())[:5]:
                            st.write(f"• {journal}: {count} papers")
                
                with col2:
                    # Publication years
                    years = distributions.get('years', {})
                    if years:
                        st.markdown("##### Publication Years")
                        sorted_years = sorted(years.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 0, reverse=True)
                        for year, count in sorted_years[:5]:
                            st.write(f"• {year}: {count} papers")
        
        else:
            st.error("Failed to load analytics")
    
    except Exception as e:
        st.error(f"Error loading analytics: {e}")


def export_session_data():
    """Export session data."""
    try:
        api_base_url = "http://localhost:8000"
        
        with st.spinner("Preparing export..."):
            response = requests.post(
                f"{api_base_url}/api/research/sessions/{st.session_state.session_id}/export?format=json&include_papers=true&include_analysis=true"
            )
        
        if response.status_code == 200:
            export_data = response.json()
            
            # Show export options
            with st.expander("📁 Export Data", expanded=True):
                st.success("Export prepared successfully!")
                
                # Display export summary
                data_summary = export_data.get('data', {})
                st.write(f"**Session:** {data_summary.get('title', 'Untitled')}")
                st.write(f"**Papers:** {len(data_summary.get('papers', []))}")
                st.write(f"**Created:** {data_summary.get('created_at', 'Unknown')}")
                
                # Download buttons would be implemented here
                st.info("In a full implementation, download buttons would be available here.")
                
                # Show preview of data structure
                if st.checkbox("Show data preview"):
                    st.json(data_summary)
        
        else:
            st.error("Failed to prepare export")
    
    except Exception as e:
        st.error(f"Error preparing export: {e}")


def show_requirements_refinement_chat(existing_req: Dict[str, Any]):
    """Show the interactive requirements refinement chat interface."""
    
    # Compact header with controls
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("← Back", key="back_to_overview", help="Return to overview"):
            st.session_state.refinement_mode = False
            st.rerun()
    
    with col2:
        st.markdown("**🧠 Expert Research Advisor**")
    
    with col3:
        # Enable proceed button if refinement is ready or if user has been chatting
        can_proceed = (
            st.session_state.refinement_stage == "ready_to_proceed" or 
            len(st.session_state.refinement_conversation) > 2
        )
        if st.button("🔍 Search", key="search_proceed_btn", disabled=not can_proceed, use_container_width=True, help="Proceed to literature search"):
            proceed_to_literature_search()
            st.rerun()
    
    # Main layout with chat and requirements side-by-side
    col_chat, col_req = st.columns([2, 1])
    
    with col_chat:
        # Scrollable chat container
        st.markdown("### 💬 Conversation")
        
        # Create scrollable container with fixed height
        chat_container = st.container()
        with chat_container:
            if st.session_state.refinement_conversation:
                # Use custom CSS for scrollable chat
                st.markdown("""
                <style>
                .chat-container {
                    height: 400px;
                    overflow-y: auto;
                    border: 1px solid #e0e0e0;
                    border-radius: 8px;
                    padding: 10px;
                    background-color: #fafafa;
                    margin-bottom: 20px;
                }
                </style>
                """, unsafe_allow_html=True)
                
                # Display messages in scrollable area
                for i, message in enumerate(st.session_state.refinement_conversation):
                    role = message.get("role", "")
                    content = message.get("content", "")
                    
                    if role == "user":
                        with st.chat_message("user"):
                            st.write(content)
                    elif role == "assistant":
                        with st.chat_message("assistant"):
                            st.write(content)
                            # Update requirements after each assistant response
                            if i == len(st.session_state.refinement_conversation) - 1:  # Latest message
                                update_requirements_from_conversation(content)
            else:
                st.info("👋 Click 'Get Expert Analysis' to start. I'll provide specific recommendations based on research best practices.")
    
    with col_req:
        show_live_requirements_update(existing_req)
    
    # Chat input area (full width)
    st.divider()
    
    # Start refinement or continue conversation
    if not st.session_state.refinement_conversation:
        if st.button("🧠 Get Expert Analysis", key="expert_analysis_btn", use_container_width=True, type="primary"):
            start_refinement_process()
            st.rerun()
    else:
        # Continue conversation
        with st.form("refinement_chat_form", clear_on_submit=True):
            user_input = st.text_area(
                "Your response:",
                placeholder="Respond to my recommendations, ask questions, or type 'accept' to use my suggestions...",
                height=80,
                help="💡 Commands: 'accept' to use recommendations, 'proceed' to finalize, or discuss alternatives"
            )
            
            col1, col2 = st.columns([3, 1])
            with col2:
                submitted = st.form_submit_button("Send", use_container_width=True)
            
            if submitted and user_input:
                continue_refinement_conversation(user_input)
                st.rerun()
    
    # Show current requirements summary in sidebar
    if existing_req or st.session_state.refinement_conversation:
        with st.expander("📋 Current Requirements Summary", expanded=False):
            if existing_req:
                if existing_req.get("research_question"):
                    st.markdown(f"**Research Question:** {existing_req['research_question']}")
                
                pico = existing_req.get("pico_elements", {})
                if any(pico.values()):
                    st.markdown("**PICO Elements:**")
                    for element, value in pico.items():
                        if value:
                            st.write(f"• {element.title()}: {value}")
                
                if existing_req.get("inclusion_criteria"):
                    st.markdown("**Inclusion Criteria:**")
                    for criterion in existing_req["inclusion_criteria"]:
                        st.write(f"• {criterion}")
            else:
                st.info("Requirements will be developed through our conversation.")


def start_refinement_process():
    """Start the interactive refinement process."""
    try:
        # Check if we have a valid session
        if not st.session_state.get("session_id") or not st.session_state.get("research_session_data"):
            st.error("Please create a research session first before starting refinement.")
            return
        
        # Get information from initial input form if available
        initial_info = st.session_state.get("initial_research_info", {})
        
        # Get current research session data
        session_data = st.session_state.research_session_data
        title = session_data.get("title", "")
        description = session_data.get("description", "")
        
        # Use research question from initial input if available, otherwise from session
        research_question = initial_info.get("research_question") or (
            session_data.get("research_questions", [{}])[0].get("question", "") 
            if session_data.get("research_questions") else ""
        )
        
        # Make API call to start refinement
        api_base_url = "http://localhost:8000"
        
        # Prepare the refinement request with initial input information
        refinement_data = {
            "action": "start",
            "title": title,
            "description": description,
            "research_question": research_question
        }
        
        # Add additional context from initial input form
        if initial_info:
            context_parts = []
            if initial_info.get("population"):
                context_parts.append(f"Population: {initial_info['population']}")
            if initial_info.get("intervention"):
                context_parts.append(f"Intervention: {initial_info['intervention']}")
            if initial_info.get("outcome"):
                context_parts.append(f"Outcome: {initial_info['outcome']}")
            if initial_info.get("additional_context"):
                context_parts.append(f"Additional context: {initial_info['additional_context']}")
            
            if context_parts:
                additional_context = "Additional information provided: " + "; ".join(context_parts)
                refinement_data["additional_context"] = additional_context

        response = requests.post(
            f"{api_base_url}/api/research/sessions/{st.session_state.session_id}/refine-requirements",
            json=refinement_data
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Add assistant message to conversation
            st.session_state.refinement_conversation.append({
                "role": "assistant",
                "content": result["response"],
                "timestamp": result["timestamp"]
            })
            
            st.session_state.refinement_stage = result["stage"]
            st.success("✨ Refinement process started!")
        else:
            st.error(f"Failed to start refinement: {response.text}")
            
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error starting refinement: {e}")


def continue_refinement_conversation(user_input: str):
    """Continue the refinement conversation."""
    try:
        # Check if we have a valid session
        if not st.session_state.get("session_id") or not st.session_state.get("research_session_data"):
            st.error("Please create a research session first before continuing refinement.")
            return
            
        # Add user message to conversation
        st.session_state.refinement_conversation.append({
            "role": "user", 
            "content": user_input,
            "timestamp": datetime.now().isoformat()
        })
        
        # Get current requirements
        existing_req = {}
        if st.session_state.research_session_data:
            context = st.session_state.research_session_data.get('context', {})
            existing_req = context.get('research_requirements', {})
        
        # Make API call to continue refinement
        api_base_url = "http://localhost:8000"
        
        response = requests.post(
            f"{api_base_url}/api/research/sessions/{st.session_state.session_id}/refine-requirements",
            json={
                "action": "continue",
                "stage": st.session_state.refinement_stage,
                "user_response": user_input,
                "current_requirements": existing_req,
                "conversation_history": st.session_state.refinement_conversation[-10:]  # Last 10 messages
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Add assistant response to conversation
            st.session_state.refinement_conversation.append({
                "role": "assistant",
                "content": result["response"],
                "timestamp": result["timestamp"]
            })
            
            # Update stage
            st.session_state.refinement_stage = result["stage"]
            
            # Check if ready to proceed to search
            if result.get("ready_to_proceed"):
                st.success("🎉 Requirements refinement complete! You can now proceed to literature search.")
                
        else:
            st.error(f"Failed to continue refinement: {response.text}")
            
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error in refinement conversation: {e}")


def proceed_to_literature_search():
    """Finalize requirements and proceed to literature search."""
    try:
        # Check if we have a valid session
        if not st.session_state.get("session_id") or not st.session_state.get("research_session_data"):
            st.error("Please create a research session first before proceeding to search.")
            return
            
        # Extract structured requirements from conversation
        api_base_url = "http://localhost:8000"
        
        response = requests.post(
            f"{api_base_url}/api/research/sessions/{st.session_state.session_id}/finalize-requirements",
            json={
                "conversation_history": st.session_state.refinement_conversation,
                "action": "extract_and_proceed"
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Update session with refined requirements
            if result.get("structured_requirements"):
                st.success("✅ Requirements finalized and transferred to literature search!")
                
                # Reset refinement state
                st.session_state.refinement_mode = False
                st.session_state.refinement_conversation = []
                st.session_state.refinement_stage = "initial"
                
                # Switch to literature search page
                st.session_state.current_page = "Literature Search"
                
            else:
                st.error("Failed to extract structured requirements.")
                
        else:
            st.error(f"Failed to finalize requirements: {response.text}")
            
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error finalizing requirements: {e}")


def show_live_requirements_update(existing_req: Dict[str, Any]):
    """Show live updating requirements panel."""
    st.markdown("### 📋 Live Requirements")
    
    # Initialize live requirements if not present
    if "live_requirements" not in st.session_state:
        st.session_state.live_requirements = existing_req.copy()
    
    req = st.session_state.live_requirements
    
    # Research Question
    if req.get("research_question"):
        st.markdown("**🎯 Research Question:**")
        st.write(req["research_question"])
    
    # PICO Elements
    pico = req.get("pico_elements", {})
    if any(pico.values()):
        st.markdown("**🔬 PICO Elements:**")
        if pico.get("population"):
            st.write(f"**P:** {pico['population']}")
        if pico.get("intervention"):
            st.write(f"**I:** {pico['intervention']}")
        if pico.get("comparison"):
            st.write(f"**C:** {pico['comparison']}")
        if pico.get("outcome"):
            st.write(f"**O:** {pico['outcome']}")
    
    # Study Types
    if req.get("study_types"):
        st.markdown("**📊 Study Types:**")
        st.write(", ".join(req["study_types"]))
    
    # Inclusion Criteria
    if req.get("inclusion_criteria"):
        st.markdown("**✅ Inclusion:**")
        for criterion in req["inclusion_criteria"][:3]:  # Show first 3
            st.write(f"• {criterion}")
        if len(req["inclusion_criteria"]) > 3:
            st.write(f"... and {len(req['inclusion_criteria']) - 3} more")
    
    # Search Terms Preview
    if req.get("search_terms"):
        st.markdown("**🔍 Key Terms:**")
        st.write(", ".join(req["search_terms"][:5]))
        if len(req["search_terms"]) > 5:
            st.write("+ more...")
    
    # Status indicator
    if st.session_state.refinement_stage == "ready_to_proceed":
        st.success("✅ Ready for search")
    elif st.session_state.refinement_conversation:
        st.info("🔄 Refining...")
    else:
        st.warning("⏳ Not started")


def update_requirements_from_conversation(assistant_message: str):
    """Extract and update requirements from assistant message."""
    try:
        # Use simple keyword extraction to update requirements
        message_lower = assistant_message.lower()
        
        # Initialize if not exists
        if "live_requirements" not in st.session_state:
            st.session_state.live_requirements = {}
        
        req = st.session_state.live_requirements
        
        # Extract population mentions
        population_keywords = ["adults", "children", "elderly", "patients with", "individuals with", "people with"]
        for keyword in population_keywords:
            if keyword in message_lower:
                # Extract context around the keyword
                start_idx = message_lower.find(keyword)
                context = assistant_message[start_idx:start_idx+100]
                if "pico_elements" not in req:
                    req["pico_elements"] = {}
                req["pico_elements"]["population"] = context.split('.')[0]
                break
        
        # Extract study type mentions
        study_keywords = ["rct", "randomized controlled trial", "observational", "cohort", "case-control"]
        study_types = []
        for keyword in study_keywords:
            if keyword in message_lower:
                if "randomized" in keyword or "rct" in keyword:
                    study_types.append("randomized_controlled_trial")
                elif "observational" in keyword:
                    study_types.append("observational")
                elif "cohort" in keyword:
                    study_types.append("cohort")
        
        if study_types:
            req["study_types"] = study_types
        
        # Extract outcome mentions
        outcome_keywords = ["outcome", "endpoint", "measure", "hba1c", "blood pressure", "quality of life"]
        for keyword in outcome_keywords:
            if keyword in message_lower:
                start_idx = message_lower.find(keyword)
                context = assistant_message[start_idx:start_idx+80]
                if "pico_elements" not in req:
                    req["pico_elements"] = {}
                req["pico_elements"]["outcome"] = context.split('.')[0]
                break
        
        # Extract search terms (look for quoted terms or specific medical terms)
        import re
        quoted_terms = re.findall(r'"([^"]*)"', assistant_message)
        medical_terms = re.findall(r'\b[A-Z][a-z]*\s*(?:[A-Z][a-z]*)*\b', assistant_message)
        
        search_terms = quoted_terms + [term for term in medical_terms if len(term) > 3][:10]
        if search_terms:
            req["search_terms"] = list(set(search_terms))
        
        # Extract inclusion criteria mentions
        if "includ" in message_lower or "criteria" in message_lower:
            # Look for bullet points or numbered lists
            criteria_patterns = re.findall(r'[•\-\*]\s*([^•\-\*\n]+)', assistant_message)
            if criteria_patterns:
                req["inclusion_criteria"] = [c.strip() for c in criteria_patterns if len(c.strip()) > 10]
        
        st.session_state.live_requirements = req
        
    except Exception as e:
        # Fail silently - requirements updating is supplementary
        pass


def load_session_data():
    """Load session data from API."""
    # This function would be implemented to refresh session data
    # For now, it's a placeholder
    pass