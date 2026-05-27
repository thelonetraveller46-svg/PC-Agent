import asyncio
import sys
import os
from datetime import datetime

# Add parent dir to path
sys.path.append(os.getcwd())

from backend.agent.orchestrator import ProductCareOrchestrator
from backend.agent.knowledge_base import KnowledgeBase
from backend.models import QueryRequest, Region, IntentType
from backend.database import QueryHistoryDB, Base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

async def verify_context_recovery():
    print("--- Starting Context Recovery Verification ---\n")
    
    # Setup in-memory DB for testing
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Initialize components
    kb = KnowledgeBase()
    orch = ProductCareOrchestrator(kb)
    
    async with async_session() as session:
        # Step 1: Simulate "error 17?" query
        print("Test Step 1: Query 'error 17?' without product")
        req1 = QueryRequest(query="error 17?", region=Region.GLOBAL)
        resp1 = await orch.process_query(req1, session)
        print(f"Agent Asked: {resp1.answer}")
        
        # Manually save to history (mimicking the actual app's persistence layer)
        history_entry = QueryHistoryDB(
            query="error 17?",
            intent=IntentType.ESAB_KNOWLEDGE,
            region=Region.GLOBAL,
            response=resp1.answer,
            timestamp=datetime.utcnow()
        )
        session.add(history_entry)
        await session.commit()
        
        # Step 2: Follow-up with "U82"
        print("\nTest Step 2: Follow-up 'U82'")
        req2 = QueryRequest(query="U82", region=Region.GLOBAL)
        
        # The FIX in orchestrator.py should now merge this into "error 17? on U82"
        resp2 = await orch.process_query(req2, session)
        
        print(f"Final Merged Query Processed: {resp2.query}")
        print(f"Final Answer (Expected grounded detail): {resp2.answer[:150]}...")
        
        # Verification assertions
        if "error 17" in resp2.query and "U82" in resp2.query:
            print("\n✅ SUCCESS: Context recovered correctly.")
        else:
            print("\n❌ FAILURE: Context merge failed.")
            
        if "Lost contact" in resp2.answer or "CAN" in resp2.answer:
             print("✅ SUCCESS: Correct U82 Error 17 manual data retrieved.")
        else:
             print("❌ FAILURE: Wrong data retrieved.")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(verify_context_recovery())
