import os
import sys
import asyncio

# Ensure backend can be imported
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

async def rebuild():
    kb = KnowledgeBase()
    kb.rebuild_index()
    print("Registry and knowledge base rebuilt successfully.")

if __name__ == "__main__":
    asyncio.run(rebuild())
