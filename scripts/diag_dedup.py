import sys, os
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _extract_error_number

kb = KnowledgeBase()

query = "error 3 on renegade"
search_query = "error renegade"  # This is what _normalize_query would produce
error_num = _extract_error_number(query)

# Exact metadata search (Stage C) - using search_query like the real pipeline does
exact_filter = {"$and": [{"product_id": {"$eq": "RENEGADE"}}, {"error_number": {"$eq": str(error_num)}}]}
exact_results = kb.search(search_query, n_results=5, where=exact_filter)
print(f"Stage C with search_query='{search_query}': {len(exact_results)} results")
for r in exact_results:
    print(f"  heading={r['metadata'].get('heading')} err={r['metadata'].get('error_number')} dist={r['distance']:.3f}")
    print(f"  text: {r['text'][:200].replace(chr(10), ' ')}")

# Now try with the actual query text
exact_results2 = kb.search(query, n_results=5, where=exact_filter)
print(f"\nStage C with query='{query}': {len(exact_results2)} results")
for r in exact_results2:
    print(f"  heading={r['metadata'].get('heading')} err={r['metadata'].get('error_number')}")

# Check: what does _normalize_query actually produce?
from backend.agent.capabilities.esab_knowledge import _normalize_query
actual_search = _normalize_query(query)
print(f"\n_normalize_query('{query}') = '{actual_search}'")

# Check the dedup: is the key already seen?
product_filter = {"product_id": {"$eq": "RENEGADE"}}
product_results = kb.search(actual_search, n_results=20, where=product_filter)
print(f"\nStage A results count: {len(product_results)}")
seen = set()
for r in product_results:
    key = r["text"][:100]
    seen.add(key)

# Now check if Stage C result would be deduped
for r in exact_results:
    key = r["text"][:100]
    is_dup = key in seen
    print(f"\nStage C result dedup check: is_dup={is_dup}")
    print(f"  key: {key}")
