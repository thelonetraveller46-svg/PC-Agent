import sys
import os

# Add the project root to python path to allow importing backend module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from backend.agent.knowledge_base import KnowledgeBase

if __name__ == "__main__":
    print("Initializing KnowledgeBase...")
    kb = KnowledgeBase()
    print("Rebuilding index to apply updated chunking rules...")
    kb.rebuild_index()
    print("Rebuild process complete!")
