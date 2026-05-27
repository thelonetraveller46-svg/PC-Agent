import asyncio
import sys
sys.path.insert(0, '.')
from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.intent_classifier import IntentClassifier
from backend.agent.capabilities.esab_knowledge import ESABKnowledgeCapability
from backend.models import Region

async def main():
    kb = KnowledgeBase(persist_directory='./data/knowledge_db')
    clf = IntentClassifier()
    cap = ESABKnowledgeCapability()
    
    q = 'what is Soft starting in U5000i?'
    print('Query:', q)
    
    e = clf.extract_entities(q)
    print('Entities:', e)
    
    result = await cap.process(q, e, Region.GLOBAL, None, kb)
    print(result)

if __name__ == '__main__':
    asyncio.run(main())
