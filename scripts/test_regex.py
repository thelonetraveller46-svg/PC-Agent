import sys, os, re
sys.path.append(os.getcwd())

from backend.agent.knowledge_base import KnowledgeBase

with open("scripts/error_table_analysis.txt", "r", encoding="utf-8") as f:
    text = f.read()
    
# Extract the parts
idx = text.find("Error code Description")
if idx != -1:
    content = text[idx:]
    kb = KnowledgeBase()
    # Mock section meta
    sec = {'chapter': 'Test', 'section': 'Test', 'subsection': 'Test', 'heading': 'Test Fault codes'}
    
    # 1. Manual check of regexes
    footer_pat = re.compile(r'\n\d{3,4}\s+\d{3,4}\s+\d{3,4}.*?ESAB AB \d{4}', re.IGNORECASE)
    header_pat = re.compile(r'\n(?:--- PAGE \d+ ---|\d{1,2}\s+[A-Z\s]{4,})', re.IGNORECASE)
    
    c_text = footer_pat.sub('\n', content)
    c_text = header_pat.sub('\n', c_text)
    
    print("--- CLEANED TEXT PREVIEW ---")
    print(c_text[:500])
    print("----------------------------")
    
    entry_starts = list(re.finditer(r'(?:\n|^)(\d{1,3})\s+([A-Z][a-z].*?)\n', c_text))
    print(f"Found {len(entry_starts)} entries with regex")
    for start in entry_starts:
        print(f"Match: {start.group(1)} - {start.group(2)}")
        
    chunks = kb._split_error_table(content, sec)
    print(f"kb._split_error_table returned {len(chunks)} chunks")
    for c in chunks:
        print(f"Chunk meta: {c['metadata']}")
        print(f"Chunk text prefix: {c['text'][:100].replace(chr(10), ' ')}")
