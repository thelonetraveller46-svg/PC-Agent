import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backend.agent.knowledge_base import KnowledgeBase

kb = KnowledgeBase(persist_directory="./data/knowledge_db")

print("--- GENERAL QUERY (No entities) ---")
res = kb.get_capability_context("power electronics", {})
print("General results:", len(res))
for r in res:
    print(r['metadata'])

print("\n--- SPECIFIC QUERY (MA25) ---")
res2 = kb.get_capability_context("power electronics", {"product_ids": ["MA25"]})
print("MA25 results:", len(res2))
for r in res2:
    print(r['metadata'])
