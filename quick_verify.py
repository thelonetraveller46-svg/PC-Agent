"""Quick ASCII-only verification of KB search results"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.intent_classifier import IntentClassifier
from backend.models import IntentType

QUERIES = [
    "what is crater fill",
    "what is burnback time",
    "what is hot start",
    "what is wire feed speed",
    "what is synergic welding",
    "explain arc force",
    "what are the error codes for Aristo",
    "how to use the remote control",
    "rebel service tool setup",
    "feed 3004 maintenance procedure",
    "U82 weld settings",
    "MA25 pulse parameters",
    "Aristo W82 installation",
    "what is WFS in MIG welding",
]

def main():
    kb = KnowledgeBase(persist_directory="./data/knowledge_db")
    clf = IntentClassifier()

    count = kb.collection.count()
    print(f"Total chunks in index: {count}")
    print()

    # Intent test
    print("=== INTENT CLASSIFICATION ===")
    for q in QUERIES:
        intent, conf = clf.classify(q)
        entities = clf.extract_entities(q)
        ok = "OK" if intent == IntentType.ESAB_KNOWLEDGE else "MISS"
        prods = entities.get("product_ids", [])
        print(f"  [{ok}] intent={intent.value:25s} conf={conf:.2f} prods={prods} | '{q}'")

    print()
    # KB search test
    print("=== KB SEARCH RESULTS ===")
    for q in QUERIES:
        results = kb.search(q, n_results=3)
        print(f"\nQuery: '{q}'")
        if not results:
            print("  NO RESULTS")
            continue
        for i, r in enumerate(results, 1):
            src = r["metadata"].get("source", "?")
            dist = r.get("distance", 0.0)
            snippet = r["text"][:120].replace("\n", " ")
            flag = "OK" if dist <= 1.2 else "HI"
            print(f"  [{flag}] #{i} dist={dist:.3f} | [{src}]")
            print(f"        {snippet}")

    print("\n=== DONE ===")

if __name__ == "__main__":
    main()
