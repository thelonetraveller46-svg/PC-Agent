import json
import os

with open('debug_report.json', 'r', encoding='utf-8') as f:
    r = json.load(f)

print(f"REPORT: Found {len(r['initial_results'])} initial chunks.")
print(f"REPORT: Found {len(r['promoted_results'])} promoted chunks.")

if r['promoted_results']:
    top = r['promoted_results'][0]
    print("\n" + "="*50)
    print("🚀 TOP RANKED CHUNK (#0):")
    print("="*50)
    print(f"Source: {top['source']}")
    print(f"Category: {top['category']}")
    print("-" * 50)
    # Print first 600 chars of text, stripping non-ascii for terminal
    text = top['text'].encode('ascii', 'ignore').decode('ascii')
    print(text[:800])
    print("="*50)
else:
    print("❌ ERROR: No promoted results found.")
