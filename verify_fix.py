"""
Verify the new retrieval logic by mocking the KB and Ollama
and checking there are no crashes and query is clean.
"""
import asyncio
import os
import sys

sys.path.append(os.getcwd())

# --- Mock KB ---
class MockKB:
    def search(self, query, n_results=5, where=None):
        print(f"  KB.search(query='{query[:60]}...', n_results={n_results}, where={where})")
        # If "None" appears in query, that is a bug
        if "None" in query:
            print(f"  ❌ BUG: 'None' found in search query!")
        else:
            print(f"  ✅ Query is clean (no 'None' injection)")
        # Return fake results
        return [
            {"text": "Burnback time is the delay after arc off.", "metadata": {"source": "U82 Manual.pdf"}, "distance": 0.6},
            {"text": "General burnback definition: controls wire stub length.", "metadata": {"source": "General Guide"}, "distance": 0.9},
        ]

# --- Mock Ollama ---
import backend.utils.ollama_service as _ollama_module

class MockOllama:
    async def generate_response(self, prompt, system_prompt):
        print(f"\n  LLM called with prompt[:120]: {prompt[:120]}...")
        return "Burnback time controls how long voltage is applied after arc off. [SOURCE: U82 Manual.pdf]"

_ollama_module.ollama_service = MockOllama()

from backend.agent.capabilities.esab_knowledge import ESABKnowledgeCapability
from backend.models import Region

class MockSession:
    pass

async def run_tests():
    cap = ESABKnowledgeCapability()

    print("\n=== TEST 1: Generic query (no product ID) ===")
    try:
        result = await cap.process("What is burnback?", {"product_ids": [], "pcn_ids": [], "component_ids": []}, Region.GLOBAL, MockSession(), MockKB())
        print(f"  ✅ No crash. Answer: {result[:80]}...")
    except Exception as e:
        print(f"  ❌ CRASH: {e}")

    print("\n=== TEST 2: Product-specific query ===")
    try:
        result = await cap.process("What is burnback?", {"product_ids": ["U82"], "pcn_ids": [], "component_ids": []}, Region.GLOBAL, MockSession(), MockKB())
        print(f"  ✅ No crash. Answer: {result[:80]}...")
    except Exception as e:
        print(f"  ❌ CRASH: {e}")
    
    print("\n=== TEST 3: Empty entities (most generic case) ===")
    try:
        result = await cap.process("How does the wire feeder work?", {}, Region.GLOBAL, MockSession(), MockKB())
        print(f"  ✅ No crash. Answer: {result[:80]}...")
    except Exception as e:
        print(f"  ❌ CRASH: {e}")

if __name__ == "__main__":
    asyncio.run(run_tests())
