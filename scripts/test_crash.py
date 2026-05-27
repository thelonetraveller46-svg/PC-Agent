import asyncio
import os
import sys

sys.path.append(os.getcwd())

from backend.agent.orchestrator import ProductCareOrchestrator
from backend.agent.knowledge_base import KnowledgeBase
from backend.database import AsyncSessionLocal as AsyncSessionFactory, QueryHistoryDB
from backend.models import QueryRequest, Region

async def test():
    kb = KnowledgeBase()
    orchestrator = ProductCareOrchestrator(kb)
    
    request = QueryRequest(query="renegade", region=Region.GLOBAL)
    
    async with AsyncSessionFactory() as session:
        # Let's insert a fake history entry to trigger the logic
        new_entry = QueryHistoryDB(
            query="what is hidden MMA function?",
            intent="esab_knowledge",
            region="Global",
            response="Which machine or product are you getting this error or question on?"
        )
        session.add(new_entry)
        await session.commit()
        
        try:
            res = await orchestrator.process_query(request, session)
            print("Response:", res.answer)
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
