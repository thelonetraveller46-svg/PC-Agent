"""Dump raw error chunk content to understand the actual format."""
import sys, os, re
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

kb = KnowledgeBase()

# Get ALL U82 error_code chunks
results = kb.search("error code descriptions", n_results=20, 
                     where={"$and": [{"product_id": {"$eq": "U82"}}, {"category": {"$eq": "error_code"}}]})

print(f"Found {len(results)} U82 error_code chunks\n")

for i, r in enumerate(results):
    text = r["text"]
    meta = r["metadata"]
    print(f"{'='*60}")
    print(f"CHUNK {i} | heading={meta.get('heading')} | chunk_index={meta.get('chunk_index')}")
    print(f"{'='*60}")
    # Print full text to see exact format
    print(text[:800])
    print("..." if len(text) > 800 else "")
    
    # Try different number patterns
    tab_nums = re.findall(r'\n(\d{1,3})\t', text)
    space_nums = re.findall(r'\n(\d{1,3})\s{2,}', text)
    standalone_nums = re.findall(r'(?:^|\n)(\d{1,3})\s+\S', text)
    
    print(f"\n  Tab-separated numbers: {tab_nums}")
    print(f"  Space-separated numbers: {space_nums}")
    print(f"  Standalone numbers: {standalone_nums}")
    print()
