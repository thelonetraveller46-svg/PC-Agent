import sys
import os
import re
import json

# Add project root to path
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _keyword_promotion, _normalize_query

def debug_retrieval():
    kb = KnowledgeBase()
    query = "What is error 17 on the U82?"
    product_id = "U82"
    
    report = {
        "query": query,
        "product_id": product_id,
        "initial_results": [],
        "promoted_results": []
    }
    
    # Simulate search
    search_query = _normalize_query(query)
    results = kb.search(search_query, n_results=15, where={"product_id": product_id})
    
    for r in results:
        report["initial_results"].append({
            "distance": r['distance'],
            "source": r['metadata'].get('source_basename'),
            "category": r['metadata'].get('category'),
            "text_preview": r['text'][:200]
        })

    # Apply promotion
    promoted = _keyword_promotion(results, query, product_id)
    
    for r in promoted:
        report["promoted_results"].append({
            "adj_distance": r.get('_adjusted_distance', 'N/A'),
            "source": r['metadata'].get('source_basename'),
            "category": r['metadata'].get('category'),
            "text": r['text']
        })

    with open('debug_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    
    print("✅ Report written to debug_report.json")

if __name__ == "__main__":
    debug_retrieval()
