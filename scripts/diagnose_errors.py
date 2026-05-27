"""Diagnose why only some error codes are retrieved correctly."""
import sys, os
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

kb = KnowledgeBase()

# 1. Check how many error_code chunks exist
print("=" * 60)
print("STEP 1: How many error_code chunks are indexed?")
print("=" * 60)
try:
    err_results = kb.search("error code descriptions", n_results=20, where={"category": {"$eq": "error_code"}})
    print(f"Found {len(err_results)} error_code chunks")
    for i, r in enumerate(err_results):
        meta = r["metadata"]
        print(f"\n  Chunk {i}: product={meta.get('product_id','?')} | heading={meta.get('heading','?')} | section={meta.get('section','?')}")
        # Show first 200 chars
        print(f"  Text preview: {r['text'][:200].replace(chr(10), ' ')}")
except Exception as e:
    print(f"Error searching error_code category: {e}")

# 2. Test specific error codes across products
print("\n" + "=" * 60)
print("STEP 2: Testing individual error code retrieval")
print("=" * 60)

test_cases = [
    ("error 5 on U82", "U82"),
    ("error 17 on U82", "U82"),
    ("error 23 on U82", "U82"),
    ("error 8 on W82", "W82"),
    ("error 3 on Aristo", "ARISTO"),
]

for query, product_id in test_cases:
    print(f"\n--- Query: '{query}' ---")
    
    # Search with product filter
    results = kb.search(query, n_results=5, where={"product_id": {"$eq": product_id}})
    if results:
        top = results[0]
        # Check if the error number is actually in the text
        import re
        err_num = re.search(r'error\s*(\d+)', query, re.IGNORECASE)
        if err_num:
            num = err_num.group(1)
            found_in_text = bool(re.search(rf'\b{num}\b', top["text"]))
            print(f"  Top result distance: {top['distance']:.3f}")
            print(f"  Heading: {top['metadata'].get('heading','?')}")
            print(f"  Section: {top['metadata'].get('section','?')}")
            print(f"  Category: {top['metadata'].get('category','?')}")
            print(f"  Error number '{num}' found in text? {found_in_text}")
            if not found_in_text:
                print(f"  *** PROBLEM: Error number not in retrieved chunk! ***")
                print(f"  Text preview: {top['text'][:300].replace(chr(10), ' ')}")
    else:
        print(f"  NO RESULTS for product {product_id}")
        # Try without filter
        fallback = kb.search(query, n_results=3)
        if fallback:
            print(f"  Fallback (no filter): {len(fallback)} results, top dist={fallback[0]['distance']:.3f}")
            print(f"  Fallback product: {fallback[0]['metadata'].get('product_id','?')}")

# 3. Check raw chunk content for error tables
print("\n" + "=" * 60)
print("STEP 3: Scanning for error table content in U82 chunks")
print("=" * 60)
u82_chunks = kb.search("U82 error", n_results=20, where={"product_id": {"$eq": "U82"}})
print(f"Total U82 chunks found: {len(u82_chunks)}")
for i, r in enumerate(u82_chunks):
    text = r["text"]
    # Count how many error numbers appear in this chunk
    error_nums = re.findall(r'\n(\d{1,3})\t', text)
    if error_nums:
        print(f"  Chunk {i} (heading={r['metadata'].get('heading','?')}, cat={r['metadata'].get('category','?')}): contains error numbers {error_nums}")
