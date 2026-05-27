import asyncio
import sys
import os
import codecs

sys.path.append(os.getcwd())

from backend.models import QueryRequest
from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.orchestrator import ProductCareOrchestrator

async def test():
    kb = KnowledgeBase()
    orch = ProductCareOrchestrator(kb)
    req = QueryRequest(query='What is error 17 on the U82?', region='Global')
    
    res = await orch.process_query(req, None)
    
    with codecs.open('api_test_output.txt', 'w', 'utf-8') as f:
        f.write(res.answer)

if __name__ == "__main__":
    asyncio.run(test())
