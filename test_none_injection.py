
import asyncio
import os
import sys

sys.path.append(os.getcwd())

from backend.agent.capabilities.esab_knowledge import ESABKnowledgeCapability
from backend.models import Region

# Mock objects
class MockSession:
    pass

class MockKB:
    def search(self, query, n_results=5, where=None):
        print(f"SEARCH CALLED WITH QUERY: '{query}'")
        print(f"WHERE FILTER: {where}")
        return []

# We need to mock ollama_service since it's imported inside the method
import backend.utils.ollama_service
class MockOllama:
    async def generate_response(self, prompt, system_prompt):
        return "Expanded Term 1, Expanded Term 2"

# Monkey patch
backend.utils.ollama_service.ollama_service = MockOllama()

async def test_injection():
    cap = ESABKnowledgeCapability()
    
    # CASE 1: No product ID
    # intent_classifier returns {'product_ids': []}
    entities = {'product_ids': [], 'pcn_ids': [], 'component_ids': []}
    
    print("\n--- CASE 1: No Product ID ---")
    try:
        await cap.process("What is burnback?", entities, Region.GLOBAL, MockSession(), MockKB())
    except Exception as e:
        print(f"CRASHED: {e}")

    # CASE 2: With Product ID
    entities_prod = {'product_ids': ['U82'], 'pcn_ids': [], 'component_ids': []}
    print("\n--- CASE 2: With Product ID ---")
    try:
        await cap.process("What is burnback?", entities_prod, Region.GLOBAL, MockSession(), MockKB())
    except Exception as e:
        print(f"CRASHED: {e}")

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(test_injection())
