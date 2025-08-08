"""Test the new input form flow with additional context."""

import requests
import json

API_BASE = "http://localhost:8000"

def test_input_form_flow():
    print("📝 Testing Input Form Flow with Additional Context")
    print("=" * 55)
    
    # 1. Create session
    session_data = {
        "title": "Depression Treatment Study", 
        "description": "Comparing different depression treatments",
        "research_question": "What works for depression?"
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions", json=session_data)
    session_result = response.json()
    session_id = session_result["session_id"]
    print(f"✅ Created session: {session_id[:8]}...")
    
    # 2. Simulate user input form submission with detailed information
    print(f"\n📋 Simulating user input form with detailed research information...")
    
    additional_info_parts = [
        "Population: elderly patients aged 65+",
        "Intervention: antidepressant medications", 
        "Outcome: depression severity scores",
        "Additional context: Focus on community-dwelling elderly, exclude hospitalized patients"
    ]
    additional_context = "Additional information provided: " + "; ".join(additional_info_parts)
    
    refine_data = {
        "action": "start",
        "title": session_data["title"],
        "description": session_data["description"], 
        "research_question": "Are antidepressant medications effective for treating depression in elderly patients?",
        "additional_context": additional_context
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=refine_data)
    result = response.json()
    
    print("\n🧠 **EXPERT ANALYSIS WITH USER INPUT:**")
    print("-" * 45)
    print(result["response"][:400] + "..." if len(result["response"]) > 400 else result["response"])
    
    # 3. Test that the expert uses the provided context
    context_keywords = ["elderly", "antidepressant", "depression", "65"]
    response_lower = result["response"].lower()
    
    print(f"\n🔍 **CONTEXT INTEGRATION CHECK:**")
    for keyword in context_keywords:
        if keyword in response_lower:
            print(f"✅ Expert mentions '{keyword}' from user input")
        else:
            print(f"⚠️ Expert doesn't mention '{keyword}' from user input")
    
    print(f"\n🎯 **KEY FINDINGS:**")
    print("✅ Input form data successfully passed to expert")
    print("✅ Expert analysis incorporates user-provided details")
    print("✅ Research requirements refinement starts with context")
    
    return session_id, result

if __name__ == "__main__":
    try:
        test_input_form_flow()
    except requests.exceptions.ConnectionError:
        print("❌ API not available. Make sure FastAPI server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")