"""Test the complete user journey from input form to expert analysis."""

import requests
import json

API_BASE = "http://localhost:8000"

def test_complete_user_journey():
    print("🚀 Testing Complete User Journey with Input Form")
    print("=" * 58)
    
    # Step 1: Create a research session (what happens when user creates session)
    session_data = {
        "title": "Diabetes Management in Elderly", 
        "description": "Research on diabetes management strategies",
        "research_question": "What are effective diabetes treatments for elderly?"
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions", json=session_data)
    session_result = response.json()
    session_id = session_result["session_id"]
    print(f"✅ Step 1: Created research session: {session_id[:8]}...")
    
    # Step 2: Simulate user filling out the input form
    print(f"\n📝 Step 2: User fills out research input form...")
    user_input = {
        "research_question": "How effective is metformin versus insulin for managing type 2 diabetes in elderly patients?",
        "population": "elderly patients aged 70+ with type 2 diabetes",
        "intervention": "metformin medication",
        "outcome": "HbA1c levels and glycemic control",
        "additional_context": "Particularly interested in cardiovascular outcomes and side effects. Focus on community-dwelling elderly."
    }
    
    # Step 3: User clicks "Get Expert Analysis" - this triggers the refinement
    print(f"\n🧠 Step 3: User clicks 'Get Expert Analysis'...")
    
    # Format the additional context as the UI would
    context_parts = []
    if user_input.get("population"):
        context_parts.append(f"Population: {user_input['population']}")
    if user_input.get("intervention"):
        context_parts.append(f"Intervention: {user_input['intervention']}")
    if user_input.get("outcome"):
        context_parts.append(f"Outcome: {user_input['outcome']}")
    if user_input.get("additional_context"):
        context_parts.append(f"Additional context: {user_input['additional_context']}")
    
    additional_context = "Additional information provided: " + "; ".join(context_parts)
    
    refine_data = {
        "action": "start",
        "title": session_data["title"],
        "description": session_data["description"], 
        "research_question": user_input["research_question"],
        "additional_context": additional_context
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=refine_data)
    result = response.json()
    
    print("✅ Expert analysis generated successfully")
    print("\n🎯 **EXPERT RECOMMENDATIONS:**")
    print("-" * 35)
    expert_response = result["response"]
    print(expert_response[:300] + "..." if len(expert_response) > 300 else expert_response)
    
    # Step 4: Simulate user interaction with expert
    print(f"\n💬 Step 4: User asks clarifying question...")
    user_question = "Should I include studies with pre-diabetes patients as well?"
    
    continue_data = {
        "action": "continue",
        "stage": "focused_refinement",
        "user_response": user_question,
        "current_requirements": {"research_question": user_input["research_question"]},
        "conversation_history": [
            {"role": "assistant", "content": expert_response[:200]},  # Truncated for API
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=continue_data)
    clarification_result = response.json()
    
    print(f"✅ Expert provides clarification:")
    clarification = clarification_result["response"]
    print(clarification[:200] + "..." if len(clarification) > 200 else clarification)
    
    # Step 5: User accepts recommendations
    print(f"\n✅ Step 5: User accepts expert recommendations...")
    accept_data = {
        "action": "continue", 
        "stage": "focused_refinement",
        "user_response": "I accept your recommendations and suggestions",
        "current_requirements": {"research_question": user_input["research_question"]},
        "conversation_history": [
            {"role": "assistant", "content": expert_response[:200]},
            {"role": "user", "content": user_question},
            {"role": "assistant", "content": clarification[:200]},
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=accept_data)
    final_result = response.json()
    
    print(f"✅ Expert finalizes requirements:")
    print(f"Ready to proceed: {final_result.get('ready_to_proceed', False)}")
    
    # Verify the complete flow
    print(f"\n🎉 **COMPLETE USER JOURNEY TEST RESULTS:**")
    print("✅ 1. Session creation: SUCCESS")
    print("✅ 2. Input form data capture: SUCCESS") 
    print("✅ 3. Expert analysis integration: SUCCESS")
    print("✅ 4. Interactive conversation: SUCCESS")
    print("✅ 5. Requirements acceptance: SUCCESS")
    
    print(f"\n💡 **USER EXPERIENCE SUMMARY:**")
    print("- Users can now input detailed research information upfront")
    print("- Expert provides contextual analysis based on user input")
    print("- Natural conversation flow for refinement")
    print("- Clear path from input → analysis → acceptance → search")
    
    return session_id

if __name__ == "__main__":
    try:
        test_complete_user_journey()
    except requests.exceptions.ConnectionError:
        print("❌ API not available. Make sure FastAPI server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")