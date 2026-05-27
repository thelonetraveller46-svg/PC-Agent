import asyncio
import sys
sys.path.insert(0, '.')
from backend.agent.orchestrator import ProductCareOrchestrator
from backend.agent.knowledge_base import KnowledgeBase
from backend.models import QueryRequest, Region

async def main():
    kb = KnowledgeBase(persist_directory='./data/knowledge_db')
    orchestrator = ProductCareOrchestrator(kb)
    
    # Spanish for "what is crater fill time?"
    req = QueryRequest(query="¿qué es el crater fill?", region=Region.GLOBAL)
    
    print(f"Testing query: {req.query}")
    # We need a mock session since we aren't using DB for KB
    result = await orchestrator.process_query(req, None)
    
    print("\n--- RESULT ---")
    print(f"Detected Lang: {result.metadata.get('detected_language')}")
    print(f"Intent: {result.intent}")
    print(f"Answer:\n{result.answer}")

if __name__ == '__main__':
    asyncio.run(main())
