import os
import sys
import asyncio

# Ensure backend can be imported
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

async def inspect():
    kb = KnowledgeBase()
    # Try searching the registry for anything
    results = kb.search_registry("")
    print(f"Registry entries found: {len(results)}")
    for res in results:
        meta = res['metadata']
        print(f"- {meta.get('doc_name')} ({meta.get('doc_id')}) | Coverage: {meta.get('product_coverage')}")

if __name__ == "__main__":
    asyncio.run(inspect())
