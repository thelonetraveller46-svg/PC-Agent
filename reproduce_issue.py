
import asyncio
import os
import sys

# Add the project root to the python path so we can import backend modules
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import ESABKnowledgeCapability
from backend.models import Region

async def reproduction():
    print("--- Initializing Knowledge Base ---")
    kb = KnowledgeBase()
    # Ensure we have some data
    kb.initialize_with_sample_knowledge()
    
    print("\n--- Testing KnowledgeBase.search directly ---")
    # Test a query that was problematic (e.g. "software version" from the test_response.json example if that was it, or a generic one)
    # The user didn't specify the exact failing query, but "none of the answers are correct" involves retrieval.
    # Let's try to search for something we know is in the sample data and see what else comes up.
    
    query = "What is the burnback time?"
    print(f"Query: '{query}'")
    results = kb.search(query, n_results=5)
    for i, res in enumerate(results):
        print(f"Result {i+1} (dist: {res.get('distance')}): {res.get('text')[:100]}... | Metadata: {res.get('metadata')}")

    print("\n--- Testing ESABKnowledgeCapability.process ---")
    # This involves the expansion logic I thought was the problem
    cap = ESABKnowledgeCapability()
    
    # Mock entities
    entities = {} 
    # Try with a product ID if possible, or without
    
    # We need to mock session and objects, but process() mainly uses the kb and ollama.
    # actually process() calls ollama_service.generate_response.
    # If we don't have ollama running, this might fail or hang.
    # Let's just test the prompt construction or the search logic if we can isolate it.
    # But wait, the user said "none of the answers are correct".
    # Let's look at what is actually in the DB first.
    
    print("\n--- Inspecting All Documents in DB ---")
    # Getting the collection directly to peek at data
    try:
        all_data = kb.collection.get()
        ids = all_data['ids']
        metadatas = all_data['metadatas']
        documents = all_data['documents']
        print(f"Total documents in DB: {len(ids)}")
        for i in range(min(10, len(ids))):
            print(f"Doc {ids[i]}: {documents[i][:100]}... | {metadatas[i]}")
    except Exception as e:
        print(f"Error inspecting DB: {e}")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(reproduction())
