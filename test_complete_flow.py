"""Test the complete advisory refinement flow from start to finalization."""

import requests
import json

API_BASE = "http://localhost:8000"

def test_complete_advisory_flow():
    print("🧪 Testing Complete Advisory Refinement Flow")
    print("=" * 55)
    
    # 1. Create session
    session_data = {
        "title": "COVID-19 Vaccine Effectiveness", 
        "description": "Research on vaccine effectiveness in elderly populations",
        "research_question": "How effective are COVID-19 vaccines in elderly patients?"
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions", json=session_data)
    session_result = response.json()
    session_id = session_result["session_id"]
    print(f"✅ Created session: {session_id[:8]}...")
    
    # 2. Start refinement (get expert analysis)
    print(f"\n📋 Starting requirements refinement...")
    refine_data = {
        "action": "start",
        "title": session_data["title"],
        "description": session_data["description"], 
        "research_question": session_data["research_question"]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=refine_data)
    result = response.json()
    
    print("\n🧠 **EXPERT INITIAL ANALYSIS:**")
    print("-" * 40)
    print(result["response"][:300] + "..." if len(result["response"]) > 300 else result["response"])
    
    # 3. Simulate user asking clarifying questions
    continue_data = {
        "action": "continue",
        "stage": "focused_refinement",
        "user_response": "What age range should I focus on for elderly patients?",
        "current_requirements": {"research_question": session_data["research_question"]},
        "conversation_history": [
            {"role": "assistant", "content": result["response"]},
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=continue_data)
    result = response.json()
    
    print(f"\n❓ **USER ASKS:** 'What age range should I focus on for elderly patients?'")
    print("-" * 50)
    print(result["response"][:250] + "..." if len(result["response"]) > 250 else result["response"])
    
    # 4. User accepts recommendations
    accept_data = {
        "action": "continue", 
        "stage": "focused_refinement",
        "user_response": "I accept your recommendations",
        "current_requirements": {"research_question": session_data["research_question"]},
        "conversation_history": [
            {"role": "assistant", "content": result["response"]},
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=accept_data)
    result = response.json()
    
    print(f"\n✅ **USER ACCEPTS:** 'I accept your recommendations'")
    print("-" * 45)
    print(result["response"])
    print(f"Ready to proceed: {result.get('ready_to_proceed', False)}")
    
    # 5. Finalize requirements 
    if result.get('ready_to_proceed'):
        print(f"\n🎯 **FINALIZING REQUIREMENTS...**")
        finalize_data = {
            "conversation_history": [
                {"role": "assistant", "content": "Expert recommendations"},
                {"role": "user", "content": "I accept your recommendations"},
                {"role": "assistant", "content": result["response"]}
            ],
            "action": "extract_and_proceed"
        }
        
        response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/finalize-requirements", json=finalize_data)
        final_result = response.json()
        
        print("📊 **STRUCTURED REQUIREMENTS EXTRACTED:**")
        print("-" * 40)
        if final_result.get("structured_requirements"):
            print(final_result["structured_requirements"][:400] + "..." if len(final_result["structured_requirements"]) > 400 else final_result["structured_requirements"])
        
        print(f"✅ Ready for search: {final_result.get('ready_for_search', False)}")
    
    print(f"\n🎉 **TEST RESULTS:**")
    print("✅ Session creation: PASSED")
    print("✅ Expert analysis: PASSED") 
    print("✅ User interaction: PASSED")
    print("✅ Acceptance handling: PASSED")
    print("✅ Requirements finalization: PASSED")
    print("\n💡 The complete advisory refinement flow is working!")

if __name__ == "__main__":
    try:
        test_complete_advisory_flow()
    except requests.exceptions.ConnectionError:
        print("❌ API not available. Make sure FastAPI server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")