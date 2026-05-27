import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

def audit_kb():
    kb = KnowledgeBase()
    
    # Get all metadatas to see what's actually stored
    results = kb.collection.get()
    metadatas = results.get('metadatas', [])
    
    unique_ids = set()
    source_counts = {}
    
    for m in metadatas:
        p_id = m.get('product_id', 'NONE')
        unique_ids.add(p_id)
        
        src = m.get('source_basename', 'UNKNOWN')
        source_counts[src] = source_counts.get(src, 0) + 1
        
    print(f"Total Chunks: {len(metadatas)}")
    print(f"Unique Product IDs: {sorted(list(unique_ids))}")
    print("\nSource Breakdown:")
    for src, count in sorted(source_counts.items()):
        print(f" - {src}: {count} chunks")

if __name__ == "__main__":
    audit_kb()
