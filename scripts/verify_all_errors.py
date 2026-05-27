"""Verify that ALL error codes now have individual chunks and are retrievable."""
import sys, os, re
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

kb = KnowledgeBase()

print("=" * 60)
print("TEST 1: Check per-error-entry chunks exist")
print("=" * 60)

# Search for chunks with error_number metadata
for err_num in ["5", "15", "16", "17", "19", "22", "23"]:
    results = kb.search(
        f"error {err_num}", 
        n_results=3, 
        where={"$and": [{"product_id": {"$eq": "U82"}}, {"category": {"$eq": "error_code"}}]}
    )
    if results:
        top = results[0]
        meta = top["metadata"]
        has_num = err_num in top["text"]
        has_meta = meta.get("error_number") == err_num
        print(f"  Error {err_num}: found={has_num} | meta_match={has_meta} | heading={meta.get('heading')} | dist={top['distance']:.3f}")
        if has_num:
            # Show first 120 chars
            first_line = top["text"][:120].replace("\n", " | ")
            print(f"    Preview: {first_line}")
    else:
        print(f"  Error {err_num}: NO RESULTS")

print()
print("=" * 60)
print("TEST 2: Full retrieval pipeline test")
print("=" * 60)

from backend.agent.capabilities.esab_knowledge import _classify_query, _weighted_rerank, _extract_error_number

test_queries = [
    ("error 5 on U82", "U82"),
    ("error 17 on U82", "U82"),
    ("error 23 on U82", "U82"),
    ("error 16 on U82", "U82"),
]

for query, product_id in test_queries:
    intent = _classify_query(query)
    error_num = _extract_error_number(query)
    
    # Simulate the retrieval pipeline
    product_filter = {"product_id": {"$eq": product_id}}
    results = kb.search(query, n_results=10, where=product_filter)
    
    # Add type-specific search
    type_filter = {"$and": [product_filter, {"category": {"$eq": "error_code"}}]}
    type_results = kb.search(query, n_results=10, where=type_filter)
    
    # Merge
    seen = set()
    combined = []
    for r in results + type_results:
        key = r["text"][:100]
        if key not in seen:
            seen.add(key)
            combined.append(r)
    
    # Rerank
    reranked = _weighted_rerank(combined, query, product_id, intent)
    
    top = reranked[0] if reranked else None
    if top:
        meta = top["metadata"]
        print(f"\n  Query: '{query}' | error_num={error_num}")
        print(f"  Top result: heading={meta.get('heading')} | error_number={meta.get('error_number')} | adj_dist={top.get('_adjusted_distance', '?'):.3f}")
        print(f"  Text: {top['text'][:150].replace(chr(10), ' ')}")
        
        if meta.get('error_number') == error_num:
            print(f"  >> PASS: Exact error entry matched!")
        elif error_num in top['text']:
            print(f"  >> PARTIAL: Error number found in text but not metadata")
        else:
            print(f"  >> FAIL: Error number NOT in top result")
    else:
        print(f"\n  Query: '{query}' -> NO RESULTS")
