"""
One-off script to rebuild the Knowledge Base index with new chunking and PDF extraction logic.
"""
import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

def main():
    print("🧹 Starting Knowledge Base Rebuild...")
    
    kb = KnowledgeBase()
    
    # Rebuild the index (deletes and re-initializes collection)
    kb.rebuild_index()
    
    print("✅ Index rebuild complete!")
    print(f"Index now contains {kb.collection.count()} chunks from the knowledge library.")

if __name__ == "__main__":
    main()
