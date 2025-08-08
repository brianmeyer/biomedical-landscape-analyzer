"""Test the advisory refinement flow."""

import requests
import json

API_BASE = "http://localhost:8000"

def test_advisory_flow():
    print("🧠 Testing Expert Advisory Refinement Flow")
    print("=" * 50)
    
    # Create session
    session_data = {
        "title": "Mental Health Study", 
        "description": "Research on depression treatments",
        "research_question": "Do antidepressants work?"
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions", json=session_data)
    session_id = response.json()["session_id"]
    print(f"📝 Created session: {session_id[:8]}...")
    
    # Start refinement (get expert analysis)
    refine_data = {
        "action": "start",
        "title": session_data["title"],
        "description": session_data["description"], 
        "research_question": session_data["research_question"]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=refine_data)
    result = response.json()
    
    print("\n🧠 **EXPERT ANALYSIS:**")
    print("-" * 30)
    print(result["response"])
    
    # Test user acceptance
    continue_data = {
        "action": "continue",
        "stage": "focused_refinement",
        "user_response": "I agree with your recommendations",
        "current_requirements": {"research_question": session_data["research_question"]},
        "conversation_history": []
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=continue_data)
    result = response.json()
    
    print(f"\n✅ **USER ACCEPTS:** 'I agree with your recommendations'")
    print("-" * 30)
    print(result["response"])
    print(f"Ready to proceed: {result.get('ready_to_proceed', False)}")
    
    print("\n🎯 **EXPECTED BEHAVIOR:**")
    print("- LLM provides specific, expert recommendations")
    print("- LLM makes judgment calls about study design")
    print("- User can accept recommendations quickly")
    print("- System recognizes acceptance and finalizes")

if __name__ == "__main__":
    try:
        test_advisory_flow()
    except requests.exceptions.ConnectionError:
        print("❌ API not available. Make sure FastAPI server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")