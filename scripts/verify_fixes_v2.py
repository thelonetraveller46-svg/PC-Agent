import sys, os
import asyncio
from typing import Dict, List, Optional

sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.esab_knowledge import _extract_error_number, _classify_query, _weighted_rerank, _assemble_context

kb = KnowledgeBase()

async def simulate_process(query: str, product_id: Optional[str] = None):
    intent = _classify_query(query)
    
    # 1. Product check (the new fix)
    tech_intents = ("error_code_lookup", "procedure", "setting_explanation", "menu_navigation", "maintenance")
    if intent in tech_intents and not product_id:
        return f"TRIGGERED PROMPT: Which machine or product are you getting this error or question on? (Intent: {intent})"
        
    combined_results = []
    seen_texts = set()

    def _add_results(results: List[Dict]) -> None:
        for r in results:
            # Use the new fix: ID-based deduplication
            chunk_id = r.get("id") or r["text"]
            if chunk_id not in seen_texts:
                seen_texts.add(chunk_id)
                combined_results.append(r)

    # Simplified search stages for verification
    where = {"product_id": {"$eq": product_id}} if product_id else None
    
    # Stage A
    res_a = kb.search(query, n_results=10, where=where)
    _add_results(res_a)
    
    # Stage C (if error)
    err_num = _extract_error_number(query)
    if err_num and product_id:
        exact_filter = {"$and": [{"product_id": {"$eq": product_id}}, {"error_number": {"$eq": str(err_num)}}]}
        res_c = kb.search(query, n_results=5, where=exact_filter)
        _add_results(res_c)
        
    # Rerank
    reranked = _weighted_rerank(combined_results, query, product_id, intent)
    
    if not reranked:
        return "No results found."
        
    return reranked[0]

async def run_tests():
    print("--- TEST 1: Error 3 on Renegade (Deduplication Check) ---")
    res1 = await simulate_process("error 3", "RENEGADE")
    if isinstance(res1, dict):
        print(f"Top Result Heading: {res1['metadata'].get('heading')}")
        print(f"Top Result Error Num: {res1['metadata'].get('error_number')}")
        print(f"Top Result text snippet: {res1['text'][:150].replace(chr(10), ' ')}")
    else:
        print(res1)
        
    print("\n--- TEST 2: General technical query WITHOUT Product ---")
    res2 = await simulate_process("what is hidden MMA functions?")
    print(res2)

    print("\n--- TEST 3: General technical query WITH Product (Renegade) ---")
    res3 = await simulate_process("what is hidden MMA functions?", "RENEGADE")
    if isinstance(res3, dict):
        print(f"Top Result Heading: {res3['metadata'].get('heading')}")
        print(f"Top Result text snippet: {res3['text'][:200].replace(chr(10), ' ')}")
    else:
        print(res3)

if __name__ == "__main__":
    asyncio.run(run_tests())
