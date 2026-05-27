
import os
import sys
import json

# Add the project root to the python path so we can import backend modules
sys.path.append(os.getcwd())

# We need to mock the async parts since we want this to be simple and synchronous where possible
# But the KnowledgeBase is synchronous, only the Capability is async.
# let's just use the KnowledgeBase directly first.

from backend.agent.knowledge_base import KnowledgeBase

def reproduction():
    log_file = "reproduction_output.txt"
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("--- Initializing Knowledge Base ---\n")
        kb = KnowledgeBase()
        # Ensure we have some data
        kb.initialize_with_sample_knowledge()
        
        f.write("\n--- Testing KnowledgeBase.search directly ---\n")
        
        # Test queries
        queries = ["What is burnback?", "software version", "IGBT replacement"]
        
        for q in queries:
            f.write(f"\nQUERY: '{q}'\n")
            results = kb.search(q, n_results=5)
            for i, res in enumerate(results):
                text_snippet = res.get('text', '')[:100].replace('\n', ' ')
                metadata = res.get('metadata', {})
                dist = res.get('distance', 'N/A')
                f.write(f"  Result {i+1} (dist: {dist}): {text_snippet}... | Metadata: {metadata}\n")

        f.write("\n--- Inspecting All Documents in DB ---\n")
        try:
            all_data = kb.collection.get()
            ids = all_data['ids']
            metadatas = all_data['metadatas']
            documents = all_data['documents']
            f.write(f"Total documents in DB: {len(ids)}\n")
            for i in range(min(10, len(ids))):
                doc_snippet = documents[i][:100].replace('\n', ' ')
                f.write(f"  Doc {ids[i]}: {doc_snippet}... | {metadatas[i]}\n")
        except Exception as e:
            f.write(f"Error inspecting DB: {e}\n")
            
    print(f"Done. Output written to {log_file}")

if __name__ == "__main__":
    reproduction()
