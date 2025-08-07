"""Research session management page."""

import streamlit as st
import requests
from datetime import datetime
from typing import Dict, Any, Optional

def show_page():
    """Show the research session management page."""
    st.header("🎯 Research Session")
    
    # Session overview
    if st.session_state.research_session_data:
        show_session_overview()
    else:
        show_new_session_form()
    
    st.divider()
    
    # Research requirements section
    show_research_requirements()


def show_session_overview():
    """Show overview of current research session."""
    data = st.session_state.research_session_data
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### Session Overview")
        st.write(f"**Title:** {data.get('title', 'Untitled Session')}")
        if data.get('description'):
            st.write(f"**Description:** {data['description']}")
        
        st.write(f"**Created:** {data.get('created_at', 'Unknown')}")
        st.write(f"**Last Updated:** {data.get('updated_at', 'Unknown')}")
        
        workflow_status = data.get('workflow_status', {})
        current_stage = workflow_status.get('current_stage', 'initialization')
        st.write(f"**Current Stage:** {current_stage.replace('_', ' ').title()}")
    
    with col2:
        st.markdown("### Quick Stats")
        
        total_papers = workflow_status.get('total_papers', 0)
        st.metric("Papers Found", total_papers)
        
        if total_papers > 0:
            papers_included = data.get('papers_included', 0)
            papers_excluded = data.get('papers_excluded', 0)
            
            col2a, col2b = st.columns(2)
            with col2a:
                st.metric("Included", papers_included)
            with col2b:
                st.metric("Excluded", papers_excluded)
        
        completed_analyses = len(workflow_status.get('completed_analyses', []))
        st.metric("Analyses Complete", completed_analyses)
    
    # Action buttons
    st.markdown("### Actions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📝 Edit Session", use_container_width=True):
            st.session_state.editing_session = True
            st.rerun()
    
    with col2:
        if st.button("📊 View Analytics", use_container_width=True):
            show_session_analytics()
    
    with col3:
        if st.button("💾 Export Data", use_container_width=True):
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
    
    # Check if we're editing
    if st.session_state.get('editing_requirements', False):
        show_requirements_form(existing_req)
    else:
        show_requirements_display(existing_req)


def show_requirements_display(requirements: Dict[str, Any]):
    """Display current research requirements."""
    if not requirements:
        st.info("No research requirements defined yet.")
        if st.button("➕ Define Research Requirements"):
            st.session_state.editing_requirements = True
            st.rerun()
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
        if st.button("✏️ Edit", use_container_width=True):
            st.session_state.editing_requirements = True
            st.rerun()
        
        if st.button("🔍 Search Now", use_container_width=True, type="primary"):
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


def create_research_session(title: str, description: str, research_question: str):
    """Create a new research session."""
    if not title:
        st.error("Please provide a title for your research session.")
        return
    
    try:
        # Create session via API
        api_base_url = "http://localhost:8000"
        
        response = requests.post(
            f"{api_base_url}/sessions",
            json={
                "session_id": st.session_state.session_id,
                "title": title,
                "description": description,
                "research_question": research_question
            }
        )
        
        if response.status_code == 200:
            st.success("Research session created successfully!")
            
            # Update session state
            session_data = response.json()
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


def load_session_data():
    """Load session data from API."""
    # This function would be implemented to refresh session data
    # For now, it's a placeholder
    pass