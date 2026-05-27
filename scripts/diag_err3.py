import sys, os
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _classify_query, _weighted_rerank, _extract_error_number

kb = KnowledgeBase()
out = []

# 1. Check if Error 3 exists for RENEGADE in DB
all_renegade = kb.collection.get(where={"$and": [{"product_id": {"$eq": "RENEGADE"}}, {"category": {"$eq": "error_code"}}]})
out.append(f"Total RENEGADE error_code chunks: {len(all_renegade['ids'])}")
for i, m in enumerate(all_renegade['metadatas']):
    if m.get('error_number'):
        out.append(f"  [{i}] error_number={m['error_number']} heading={m.get('heading')} chunk_idx={m.get('chunk_index')}")

# 2. Direct metadata search for error_number=3
err3_results = kb.collection.get(where={"$and": [{"product_id": {"$eq": "RENEGADE"}}, {"error_number": {"$eq": "3"}}]})
out.append(f"\nDirect metadata query for error_number='3' + product RENEGADE: {len(err3_results['ids'])} results")
if err3_results['documents']:
    for doc in err3_results['documents']:
        out.append(f"  Text: {doc[:200].replace(chr(10), ' ')}")

# 3. Simulate the retrieval pipeline
query = "error 3 on renegade"
error_num = _extract_error_number(query)
out.append(f"\nExtracted error_num from '{query}': {error_num}")

# Stage A: product filter
product_filter = {"product_id": {"$eq": "RENEGADE"}}
product_results = kb.search(query, n_results=10, where=product_filter)
out.append(f"\nStage A (product filter): {len(product_results)} results")
for i, r in enumerate(product_results[:3]):
    out.append(f"  [{i}] dist={r['distance']:.3f} heading={r['metadata'].get('heading')} err_num={r['metadata'].get('error_number')}")
    out.append(f"       text: {r['text'][:120].replace(chr(10), ' ')}")

# Stage B: type filter
type_filter = {"$and": [product_filter, {"category": {"$eq": "error_code"}}]}
type_results = kb.search(query, n_results=10, where=type_filter)
out.append(f"\nStage B (type filter): {len(type_results)} results")
for i, r in enumerate(type_results[:3]):
    out.append(f"  [{i}] dist={r['distance']:.3f} heading={r['metadata'].get('heading')} err_num={r['metadata'].get('error_number')}")

# Stage C: exact metadata
exact_filter = {"$and": [{"product_id": {"$eq": "RENEGADE"}}, {"error_number": {"$eq": str(error_num)}}]}
exact_results = kb.search(query, n_results=5, where=exact_filter)
out.append(f"\nStage C (exact metadata): {len(exact_results)} results")
for i, r in enumerate(exact_results[:3]):
    out.append(f"  [{i}] dist={r['distance']:.3f} heading={r['metadata'].get('heading')} err_num={r['metadata'].get('error_number')}")
    out.append(f"       text: {r['text'][:200].replace(chr(10), ' ')}")

with open("scripts/diag_err3.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
