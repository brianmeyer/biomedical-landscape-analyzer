"""Test the finalization logic independently."""

# Test finalization keywords
finalization_keywords = [
    "proceed", "finalize", "done", "ready", "search", "yes", 
    "proceed to search", "start search", "move forward", "next"
]

test_responses = [
    "proceed",
    "I'm ready to proceed",
    "let's finalize this",
    "done with refinement", 
    "ready to search",
    "yes let's move forward",
    "I think this is good enough, proceed to search",
    "still refining the population"
]

print("Testing finalization detection:")
for response in test_responses:
    user_lower = response.lower().strip()
    wants_to_proceed = any(keyword in user_lower for keyword in finalization_keywords)
    status = "✅ FINALIZE" if wants_to_proceed else "⏳ CONTINUE"
    print(f"{status}: '{response}'")

print("\n" + "="*50)
print("Expected behavior:")
print("- Short commands like 'proceed', 'ready', 'yes' should finalize")  
print("- Longer responses containing these words should finalize")
print("- Other responses should continue refinement")