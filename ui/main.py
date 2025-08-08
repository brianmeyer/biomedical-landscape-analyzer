"""Main Streamlit application for biomedical landscape analyzer."""

import streamlit as st
import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import requests
import websockets
import threading
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Import page modules
from app_pages import research_session, literature_search, landscape_analysis, data_processing, results_synthesis
from components import sidebar, chat_interface, progress_tracker, data_visualizer

# Configure Streamlit page
st.set_page_config(
    page_title="Biomedical Landscape Analyzer",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration
API_BASE_URL = "http://localhost:8000"
WEBSOCKET_URL = "ws://localhost:8000"

# Initialize session state
def initialize_session_state():
    """Initialize Streamlit session state variables."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.session_needs_creation = True
    
    if "current_page" not in st.session_state:
        st.session_state.current_page = "Research Session"
    
    if "research_session_data" not in st.session_state:
        st.session_state.research_session_data = {}
    
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    
    if "workflow_stage" not in st.session_state:
        st.session_state.workflow_stage = "initialization"
    
    if "papers" not in st.session_state:
        st.session_state.papers = []
    
    if "analysis_results" not in st.session_state:
        st.session_state.analysis_results = {}
    
    if "websocket_connected" not in st.session_state:
        st.session_state.websocket_connected = False


def make_api_request(endpoint: str, method: str = "GET", data: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
    """Make a request to the FastAPI backend."""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        
        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data)
        elif method == "PUT":
            response = requests.put(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)
        else:
            st.error(f"Unsupported HTTP method: {method}")
            return None
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API request failed: {response.status_code} - {response.text}")
            return None
    
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
        return None
    except Exception as e:
        st.error(f"Error making API request: {e}")
        return None


def send_chat_message(message: str) -> Optional[str]:
    """Send a chat message to the orchestrator."""
    try:
        response = make_api_request(
            f"/chat/{st.session_state.session_id}",
            method="POST",
            data={
                "message": message,
                "context": {
                    "current_page": st.session_state.current_page,
                    "workflow_stage": st.session_state.workflow_stage
                }
            }
        )
        
        if response:
            return response.get("response", "No response received")
        
        return None
    
    except Exception as e:
        st.error(f"Error sending chat message: {e}")
        return None


def load_session_data():
    """Load session data from the API."""
    try:
        # Create session if it doesn't exist
        if getattr(st.session_state, 'session_needs_creation', False):
            session_data = {
                "title": "New Research Session",
                "description": "Biomedical literature analysis session"
            }
            
            create_response = make_api_request("/api/research/sessions", method="POST", data=session_data)
            if create_response and "session_id" in create_response:
                st.session_state.session_id = create_response["session_id"]
                st.session_state.session_needs_creation = False
        
        response = make_api_request(f"/api/research/sessions/{st.session_state.session_id}")
        
        if response:
            st.session_state.research_session_data = response
            st.session_state.workflow_stage = response.get("workflow_stage", "initialization")
        
        # Load chat messages
        messages_response = make_api_request(f"/api/chat/sessions/{st.session_state.session_id}/messages?limit=50")
        if messages_response:
            st.session_state.chat_messages = messages_response.get("messages", [])
        
        # Load papers
        papers_response = make_api_request(f"/api/research/sessions/{st.session_state.session_id}/papers")
        if papers_response:
            st.session_state.papers = papers_response.get("papers", [])
        
    except Exception as e:
        st.error(f"Error loading session data: {e}")


def main():
    """Main Streamlit application."""
    initialize_session_state()
    
    # Custom CSS
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    
    .workflow-stage {
        background-color: #e8f4f8;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    
    .chat-message {
        padding: 0.5rem 1rem;
        margin: 0.5rem 0;
        border-radius: 0.5rem;
    }
    
    .user-message {
        background-color: #e3f2fd;
        margin-left: 2rem;
    }
    
    .assistant-message {
        background-color: #f3e5f5;
        margin-right: 2rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<div class="main-header">🔬 Biomedical Landscape Analyzer</div>', unsafe_allow_html=True)
    
    # Load session data
    load_session_data()
    
    # Sidebar navigation
    with st.sidebar:
        st.title("Navigation")
        
        # Current session info
        st.markdown("### Current Session")
        st.write(f"**Session ID:** {st.session_state.session_id[:8]}...")
        st.write(f"**Stage:** {st.session_state.workflow_stage.replace('_', ' ').title()}")
        
        if st.session_state.papers:
            st.write(f"**Papers:** {len(st.session_state.papers)}")
        
        st.divider()
        
        # Page selection
        pages = [
            "Research Session",
            "Literature Search", 
            "Landscape Analysis",
            "Data Processing",
            "Results & Synthesis",
            "Chat Interface"
        ]
        
        selected_page = st.radio("Select Page", pages, index=pages.index(st.session_state.current_page))
        
        if selected_page != st.session_state.current_page:
            st.session_state.current_page = selected_page
            st.rerun()
        
        st.divider()
        
        # Quick actions
        st.markdown("### Quick Actions")
        
        if st.button("🔄 Refresh Data", use_container_width=True):
            load_session_data()
            st.rerun()
        
        if st.button("📊 Show Status", use_container_width=True):
            status_response = make_api_request(f"/status")
            if status_response:
                st.json(status_response)
        
        if st.button("🆕 New Session", use_container_width=True):
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.research_session_data = {}
            st.session_state.chat_messages = []
            st.session_state.workflow_stage = "initialization"
            st.session_state.papers = []
            st.session_state.analysis_results = {}
            st.rerun()
        
        # System status
        st.divider()
        st.markdown("### System Status")
        
        # Check API health
        health_response = make_api_request("/health")
        if health_response:
            st.success("✅ API Connected")
        else:
            st.error("❌ API Disconnected")
        
        # Show basic stats
        if st.session_state.research_session_data:
            data = st.session_state.research_session_data
            workflow_status = data.get("workflow_status", {})
            
            st.metric("Papers Found", workflow_status.get("total_papers", 0))
            
            completed_analyses = len(workflow_status.get("completed_analyses", []))
            st.metric("Analyses Complete", completed_analyses)
    
    # Main content area
    if st.session_state.current_page == "Research Session":
        research_session.show_page()
    
    elif st.session_state.current_page == "Literature Search":
        literature_search.show_page()
    
    elif st.session_state.current_page == "Landscape Analysis":
        landscape_analysis.show_page()
    
    elif st.session_state.current_page == "Data Processing":
        data_processing.show_page()
    
    elif st.session_state.current_page == "Results & Synthesis":
        results_synthesis.show_page()
    
    elif st.session_state.current_page == "Chat Interface":
        show_chat_interface()
    
    # Footer
    st.divider()
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.caption(f"Session: {st.session_state.session_id[:8]}")
    
    with col2:
        st.caption(f"Stage: {st.session_state.workflow_stage}")
    
    with col3:
        st.caption(f"Last Updated: {datetime.now().strftime('%H:%M:%S')}")


def show_chat_interface():
    """Show the chat interface for interacting with the orchestrator."""
    st.header("💬 Chat with Research Assistant")
    
    st.markdown("""
    Ask questions, request analyses, or get guidance on your research workflow. 
    The assistant will coordinate with specialized agents to help you complete your systematic review.
    """)
    
    # Display chat history
    chat_container = st.container()
    
    with chat_container:
        if st.session_state.chat_messages:
            for message in reversed(st.session_state.chat_messages[-10:]):  # Show last 10 messages
                role = message.get("role", "unknown")
                content = message.get("content", "")
                agent_type = message.get("agent_type")
                
                if role == "user":
                    st.markdown(f'<div class="chat-message user-message"><strong>You:</strong> {content}</div>', 
                              unsafe_allow_html=True)
                elif role == "assistant":
                    agent_label = f" ({agent_type})" if agent_type else ""
                    st.markdown(f'<div class="chat-message assistant-message"><strong>Assistant{agent_label}:</strong> {content}</div>', 
                              unsafe_allow_html=True)
        else:
            st.info("No messages yet. Start a conversation below!")
    
    # Chat input
    st.divider()
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        user_message = st.text_input(
            "Message",
            placeholder="Ask a question or request an analysis...",
            key="chat_input"
        )
    
    with col2:
        send_button = st.button("Send", use_container_width=True)
    
    # Quick action buttons
    st.markdown("#### Quick Actions")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔍 Search Papers", use_container_width=True):
            user_message = "Search for papers related to my research question"
            send_button = True
    
    with col2:
        if st.button("📊 Analyze Landscape", use_container_width=True):
            user_message = "Perform landscape analysis on my papers"
            send_button = True
    
    with col3:
        if st.button("📋 Extract Data", use_container_width=True):
            user_message = "Extract structured data from papers"
            send_button = True
    
    with col4:
        if st.button("📈 Generate Report", use_container_width=True):
            user_message = "Generate a comprehensive research report"
            send_button = True
    
    # Handle message sending
    if send_button and user_message:
        with st.spinner("Sending message..."):
            # Add user message to display
            st.session_state.chat_messages.append({
                "role": "user",
                "content": user_message,
                "timestamp": datetime.now().isoformat()
            })
            
            # Send to API
            response = send_chat_message(user_message)
            
            if response:
                # Add assistant response
                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": response,
                    "timestamp": datetime.now().isoformat(),
                    "agent_type": "orchestrator"
                })
                
                # Refresh session data to get any updates
                load_session_data()
            
            st.rerun()
    
    # Chat suggestions
    st.markdown("#### Suggested Questions")
    suggestions = [
        "What can I do at this stage?",
        "Show me my current progress",
        "Help me define my research question",
        "What analyses are available?",
        "Export my results",
        "Start over with a new session"
    ]
    
    cols = st.columns(2)
    for i, suggestion in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(f"💡 {suggestion}", key=f"suggestion_{i}"):
                # Auto-fill the input
                st.session_state.chat_input = suggestion


def show_progress_overview():
    """Show a comprehensive progress overview."""
    st.header("📊 Research Progress Overview")
    
    if not st.session_state.research_session_data:
        st.info("No session data available. Please start a new research session.")
        return
    
    workflow_status = st.session_state.research_session_data.get("workflow_status", {})
    
    # Progress metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Papers Found",
            workflow_status.get("total_papers", 0),
            help="Total number of papers retrieved from searches"
        )
    
    with col2:
        completed = len(workflow_status.get("completed_analyses", []))
        st.metric(
            "Analyses Complete",
            completed,
            help="Number of completed analysis types"
        )
    
    with col3:
        papers_included = sum(1 for p in st.session_state.papers if p.get("inclusion_decision") == True)
        st.metric(
            "Papers Included",
            papers_included,
            help="Papers meeting inclusion criteria"
        )
    
    with col4:
        current_stage = workflow_status.get("current_stage", "initialization")
        stage_display = current_stage.replace("_", " ").title()
        st.metric(
            "Current Stage",
            stage_display,
            help="Current workflow stage"
        )
    
    # Workflow progress
    st.markdown("### Workflow Progress")
    
    stages = [
        "Initialization",
        "Requirements Gathering", 
        "Literature Search",
        "Landscape Analysis",
        "Data Processing",
        "Synthesis",
        "Completed"
    ]
    
    current_stage_idx = 0
    current_stage_name = workflow_status.get("current_stage", "initialization")
    
    for i, stage in enumerate(stages):
        if stage.lower().replace(" ", "_") == current_stage_name:
            current_stage_idx = i
            break
    
    progress = (current_stage_idx + 1) / len(stages)
    st.progress(progress)
    
    # Show stage details
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Completed Stages")
        for i in range(current_stage_idx + 1):
            st.success(f"✅ {stages[i]}")
    
    with col2:
        st.markdown("#### Remaining Stages")
        for i in range(current_stage_idx + 1, len(stages)):
            st.info(f"⏳ {stages[i]}")


if __name__ == "__main__":
    main()