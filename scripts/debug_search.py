import sys
import os
import re

# Fix for Windows console/redirection encoding
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Add project root to path
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _keyword_promotion, _normalize_query

def debug_retrieval():
    kb = KnowledgeBase()
    query = "What is error 17 on the U82?"
    product_id = "U82"
    
    print(f"DEBUG: Query = '{query}'")
    print(f"DEBUG: Product ID = '{product_id}'")
    
    # Simulate search
    search_query = _normalize_query(query)
    results = kb.search(search_query, n_results=15, where={"product_id": product_id})
    
    print(f"\n--- INITIAL RESULTS (Count: {len(results)}) ---")
    for i, r in enumerate(results[:5]):
        print(f"[{i}] Distance: {r['distance']:.4f}")
        print(f"    Source: {r['metadata'].get('source_basename')}")
        print(f"    Category: {r['metadata'].get('category')}")
        print(f"    Text: {r['text'][:150].replace('\n', ' ')}...")

    # Apply promotion
    promoted = _keyword_promotion(results, query, product_id)
    
    print(f"\n--- PROMOTED RESULTS (Top 5) ---")
    for i, r in enumerate(promoted[:5]):
        print(f"[{i}] Adj. Distance: {r.get('_adjusted_distance', 'N/A')}")
        print(f"    Source: {r['metadata'].get('source_basename')}")
        print(f"    Category: {r['metadata'].get('category')}")
        print(f"    Text: {r['text'][:300].replace('\n', ' ')}...")

if __name__ == "__main__":
    debug_retrieval()
