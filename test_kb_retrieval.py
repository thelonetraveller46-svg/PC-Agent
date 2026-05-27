"""
Test script: Validates knowledge base retrieval quality after fixes.

Run from the product-care-agent directory:
    python test_kb_retrieval.py

This script:
1. Rebuilds the KB index with new chunk parameters
2. Runs targeted queries and prints scores + text snippets
3. Tests the intent classifier routing for prodcution queries
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.intent_classifier import IntentClassifier
from backend.models import IntentType

# ─────────────────────────────────────────────
QUERIES_TO_TEST = [
    # Original welding term queries
    "what is crater fill",
    "what is burnback time",
    "what is hot start",
    "what is wire feed speed",
    "what is synergic welding",
    "explain arc force",
    # Queries targeting specific PDFs without obvious product IDs
    "what are the error codes for Aristo",        # Aristo comm error codes.pdf
    "how to use the remote control",              # Remote Manual.pdf
    "rebel service tool setup",                   # Rebel Service Tool Manual.pdf
    "feed 3004 maintenance procedure",            # Feed3004,4804 service manual.pdf
    # Product-specific queries
    "U82 weld settings",                          # U82 Manual.pdf
    "MA25 pulse parameters",                      # MA25 Pulse Manual.pdf
    "Aristo W82 installation",                    # Aristo W82-IM.pdf
    # Abbreviation test
    "what is WFS in MIG welding",                 # abbreviation expansion test
]
# ─────────────────────────────────────────────

def print_separator(title=""):
    print("\n" + "=" * 70)
    if title:
        print(f"  {title}")
        print("=" * 70)


def test_intent_routing():
    print_separator("INTENT CLASSIFIER TEST")
    clf = IntentClassifier()
    for q in QUERIES_TO_TEST:
        intent, conf = clf.classify(q)
        entities = clf.extract_entities(q)
        ok = "✅" if intent == IntentType.ESAB_KNOWLEDGE else "❌"
        print(f"{ok}  [{intent.value:25s}] conf={conf:.2f}  | '{q}'")
        if entities.get("product_ids"):
            print(f"    Products detected: {entities['product_ids']}")


def test_kb_search(kb: KnowledgeBase):
    print_separator("KNOWLEDGE BASE SEARCH TEST")
    for q in QUERIES_TO_TEST:
        print(f"\nQuery: '{q}'")
        results = kb.search(q, n_results=5)
        if not results:
            print("  ⚠️  No results returned")
            continue
        for i, r in enumerate(results, 1):
            src = r["metadata"].get("source", "?")
            dist = r.get("distance", 0.0)
            snippet = r["text"][:120].replace("\n", " ")
            flag = "✅" if dist <= 1.2 else "⚠️ "
            print(f"  {flag} #{i} dist={dist:.3f} | [{src}]")
            print(f"      {snippet}...")


def main():
    print_separator("KNOWLEDGE BASE RETRIEVAL VERIFICATION")

    # Point to the project-local data directory
    kb = KnowledgeBase(persist_directory="./data/knowledge_db")

    print("\n🔄  Rebuilding knowledge base index with updated chunk parameters …")
    print("    (This re-indexes all PDFs in ./data/knowledge/ – may take a minute)")
    kb.rebuild_index()
    print("✅  Rebuild complete.\n")

    count = kb.collection.count()
    print(f"📊  Total chunks in index: {count}")

    test_intent_routing()
    test_kb_search(kb)

    print_separator("DONE")
    print("If intent routing shows ✅ for all ESAB_KNOWLEDGE rows, and")
    print("KB search shows distances < 1.2 with relevant snippet text,")
    print("the retrieval fix is working correctly.")


if __name__ == "__main__":
    main()
