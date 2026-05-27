import os
import sys
import asyncio

# Ensure backend can be imported
sys.path.append(os.getcwd())

from backend.agent.orchestrator import ProductCareOrchestrator
from backend.agent.knowledge_base import KnowledgeBase
from backend.database import AsyncSessionLocal
from backend.models import QueryRequest, Region

async def verify():
    kb = KnowledgeBase()
    orchestrator = ProductCareOrchestrator(kb)
    
    # Test Question that should hit multiple manuals
    query = "What is the duty cycle for Aristo Mig 5000i and Renegade?"
    request = QueryRequest(query=query, region=Region.GLOBAL)
    
    print(f"\nTesting Query: {query}")
    print("-" * 50)
    
    async with AsyncSessionLocal() as session:
        try:
            res = await orchestrator.process_query(request, session)
            print("\nRAW RESPONSE:\n")
            # Force sys.stdout to use utf-8 for printing emojis on Windows
            import sys
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
            print(res.answer)
            print("\n" + "=" * 50)
            
            # Validation checks
            if "📄 Document:" in res.answer and "📌 Section(s):" in res.answer:
                print("\n✅ SUCCESS: Correct Output Format detected.")
            else:
                print("\n❌ FAILURE: Missing mandatory document/section headers.")
                
            if "Aristo" in res.answer and "Renegade" in res.answer:
                print("✅ SUCCESS: Multi-document retrieval confirmed.")
            else:
                print("❌ FAILURE: Did not retrieve information from both documents.")
                
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify())
