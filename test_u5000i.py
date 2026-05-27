import sys
sys.path.insert(0, '.')
from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.intent_classifier import IntentClassifier

kb = KnowledgeBase(persist_directory='./data/knowledge_db')
clf = IntentClassifier()

q = 'what is Soft starting in U5000i?'
print('Query:', q)

entities = clf.extract_entities(q)
print('Entities:', entities)

results = kb.search(q, n_results=10)
for i, r in enumerate(results):
    dist = r.get('distance', 0)
    src = r['metadata'].get('source', '')
    text = r['text'].replace('\n', ' ')[:80]
    print(f"[{i}] dist={dist:.3f} src={src}")
    print(f"    {text}")
