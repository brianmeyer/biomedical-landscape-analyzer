"""Simple test UI to debug issues."""

import streamlit as st

st.title("🔬 Test UI")

st.write("This is a test page to check if Streamlit is working properly.")

# Test session state
if "test_counter" not in st.session_state:
    st.session_state.test_counter = 0

if st.button("Test Button"):
    st.session_state.test_counter += 1
    st.rerun()

st.write(f"Button clicked {st.session_state.test_counter} times")

# Test navigation
pages = ["Page 1", "Page 2", "Page 3"]
selected = st.selectbox("Select Page", pages)
st.write(f"You selected: {selected}")

# Test refinement mode simulation
if "refinement_mode" not in st.session_state:
    st.session_state.refinement_mode = False

if st.button("🤖 Start Refinement Mode"):
    st.session_state.refinement_mode = True
    st.rerun()

if st.button("← Exit Refinement Mode"):
    st.session_state.refinement_mode = False
    st.rerun()

if st.session_state.refinement_mode:
    st.success("✅ Refinement mode is ACTIVE")
    st.write("This would show the refinement chat interface")
else:
    st.info("Refinement mode is inactive")
    st.write("This would show the regular requirements display")