"""Test refinement interface in isolation."""

import streamlit as st
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Refinement Test",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Requirements Refinement Test")

# Initialize session state
if "refinement_mode" not in st.session_state:
    st.session_state.refinement_mode = False
if "refinement_conversation" not in st.session_state:
    st.session_state.refinement_conversation = []

# Show current state
st.write("**Current State:**")
st.write(f"- Refinement Mode: {st.session_state.refinement_mode}")
st.write(f"- Conversation Length: {len(st.session_state.refinement_conversation)}")

# Mode selection
st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🤖 Enter Refinement Mode", use_container_width=True, type="primary"):
        st.session_state.refinement_mode = True
        st.rerun()

with col2:
    if st.button("📝 Manual Mode", use_container_width=True):
        st.session_state.refinement_mode = False
        st.rerun()

with col3:
    if st.button("🔄 Reset All", use_container_width=True):
        st.session_state.refinement_mode = False
        st.session_state.refinement_conversation = []
        st.rerun()

st.divider()

# Show appropriate interface
if st.session_state.refinement_mode:
    st.success("🤖 **REFINEMENT MODE ACTIVE**")
    
    st.markdown("### AI-Powered Requirements Refinement")
    st.info("This is where the interactive refinement would happen.")
    
    # Simple chat interface
    if st.button("Start Mock Conversation"):
        st.session_state.refinement_conversation = [
            {"role": "assistant", "content": "Hello! I'm here to help refine your research requirements. What's your research question?", "timestamp": datetime.now().isoformat()},
        ]
        st.rerun()
    
    # Display conversation
    if st.session_state.refinement_conversation:
        st.markdown("#### Conversation:")
        for msg in st.session_state.refinement_conversation:
            role = msg["role"]
            content = msg["content"]
            
            if role == "user":
                with st.chat_message("user"):
                    st.write(content)
            else:
                with st.chat_message("assistant"):
                    st.write(content)
    
    # Input area
    if st.session_state.refinement_conversation:
        user_input = st.text_area("Your response:", height=100)
        
        if st.button("Send Response") and user_input:
            # Add user message
            st.session_state.refinement_conversation.append({
                "role": "user",
                "content": user_input,
                "timestamp": datetime.now().isoformat()
            })
            
            # Add mock assistant response
            st.session_state.refinement_conversation.append({
                "role": "assistant", 
                "content": f"Thanks for sharing: '{user_input}'. This is a mock response to test the interface.",
                "timestamp": datetime.now().isoformat()
            })
            st.rerun()
            
    # Back button
    if st.button("← Exit Refinement Mode"):
        st.session_state.refinement_mode = False
        st.rerun()
        
else:
    st.info("👁️ **DISPLAY MODE**")
    
    st.markdown("### Research Requirements Display")
    st.write("No research requirements defined yet.")
    
    if st.button("🤖 Start Interactive Refinement", type="primary"):
        st.session_state.refinement_mode = True
        st.rerun()

# Debug section
st.divider()
st.markdown("### Debug Information")
st.json({
    "refinement_mode": st.session_state.refinement_mode,
    "conversation_count": len(st.session_state.refinement_conversation),
    "session_state_keys": list(st.session_state.keys())
})