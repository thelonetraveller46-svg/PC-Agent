import sys, os
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _classify_query, _weighted_rerank, _extract_error_number

kb = KnowledgeBase()
out = []

query = "error 3 on renegade"
product_id = "RENEGADE"
intent = _classify_query(query)
error_num = _extract_error_number(query)

# Simulate full retrieval exactly as ESABKnowledgeCapability.process() does
combined_results = []
seen_texts = set()

def _add_results(results):
    for r in results:
        key = r["text"][:100]
        if key not in seen_texts:
            seen_texts.add(key)
            combined_results.append(r)

# Stage A
product_filter = {"product_id": {"$eq": product_id}}
product_results = kb.search(query, n_results=20, where=product_filter)
_add_results(product_results)

# Stage B
type_filter = {"$and": [product_filter, {"category": {"$eq": "error_code"}}]}
type_results = kb.search(query, n_results=10, where=type_filter)
_add_results(type_results)

# Stage C
exact_filter = {"$and": [{"product_id": {"$eq": product_id}}, {"error_number": {"$eq": str(error_num)}}]}
code_results = kb.search(query, n_results=5, where=exact_filter)
_add_results(code_results)

# Fallback
fallback = kb.search(f"{product_id} error {error_num}", n_results=5)
_add_results(fallback)

out.append(f"Total combined before rerank: {len(combined_results)}")

# Rerank
reranked = _weighted_rerank(combined_results, query, product_id, intent)

out.append(f"\nTop 5 after reranking:")
for i, r in enumerate(reranked[:5]):
    m = r['metadata']
    out.append(f"  Rank {i+1}: adj_dist={r.get('_adjusted_distance', '?'):.3f} | base_dist={r.get('distance', '?'):.3f} | heading={m.get('heading')} | err_num={m.get('error_number')} | category={m.get('category')}")
    out.append(f"           text: {r['text'][:150].replace(chr(10), ' ')}")

with open("scripts/diag_rerank.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
