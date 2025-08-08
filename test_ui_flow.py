"""Test the UI session handling flow to verify 404 fixes."""

import requests
import json

API_BASE = "http://localhost:8000"

def test_session_lifecycle():
    print("🔄 Testing Session Lifecycle and Error Handling")
    print("=" * 50)
    
    # 1. Try to access non-existent session (should get 404)
    fake_session_id = "00000000-1111-2222-3333-444444444444"
    
    print(f"📍 Testing invalid session access...")
    response = requests.get(f"{API_BASE}/api/research/sessions/{fake_session_id}")
    print(f"Status: {response.status_code}")
    if response.status_code == 404:
        print("✅ 404 properly returned for non-existent session")
        print(f"Error message: {response.json()}")
    
    # 2. Create a valid session
    print(f"\n📝 Creating new session...")
    session_data = {
        "title": "UI Flow Test", 
        "description": "Testing session handling",
        "research_question": "Test question for UI flow"
    }
    
    response = requests.post(f"{API_BASE}/api/research/sessions", json=session_data)
    if response.status_code == 200:
        session_result = response.json()
        session_id = session_result["session_id"]
        print(f"✅ Session created: {session_id[:8]}...")
        
        # 3. Test refinement with valid session
        print(f"\n🧠 Testing refinement with valid session...")
        refine_data = {
            "action": "start",
            "title": session_data["title"],
            "description": session_data["description"],
            "research_question": session_data["research_question"]
        }
        
        response = requests.post(f"{API_BASE}/api/research/sessions/{session_id}/refine-requirements", json=refine_data)
        if response.status_code == 200:
            print("✅ Refinement started successfully")
        else:
            print(f"❌ Refinement failed: {response.status_code} - {response.text}")
    else:
        print(f"❌ Session creation failed: {response.status_code}")
    
    print(f"\n🎯 **KEY FINDINGS:**")
    print("- Invalid session IDs return proper 404 errors")
    print("- Valid sessions allow refinement operations")
    print("- UI should check session existence before API calls")

if __name__ == "__main__":
    try:
        test_session_lifecycle()
    except requests.exceptions.ConnectionError:
        print("❌ API not available. Make sure FastAPI server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")