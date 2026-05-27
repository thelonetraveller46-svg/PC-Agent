import sys, os, re

sys.path.append(os.getcwd())
from backend.agent.knowledge_base import KnowledgeBase

with open("scripts/error_table_analysis.txt", "r", encoding="utf-8") as f:
    text = f.read()

idx = text.find("Error code Description")
if idx != -1:
    content = text[idx:]
    kb = KnowledgeBase()
    sec = {'chapter': 'Test', 'section': 'Test', 'subsection': 'Test', 'heading': 'Test Fault codes'}
    
    footer_pat = re.compile(r'\n\d{3,4}\s+\d{3,4}\s+\d{3,4}.*?ESAB AB \d{4}', re.IGNORECASE)
    header_pat = re.compile(r'\n(?:--- PAGE \d+ ---|\d{1,2}\s+[A-Z\s]{4,})', re.IGNORECASE)
    
    c_text = footer_pat.sub('\n', content)
    c_text = header_pat.sub('\n', c_text)
    
    entry_starts = list(re.finditer(r'(?:\n|^)(\d{1,3})\s+([A-Z][a-z].*?)\n', c_text))
    
    with open("scripts/regex_debug.txt", "w", encoding="utf-8") as out:
        out.write(c_text[:1000] + "\n\n")
        out.write(f"Matches count: {len(entry_starts)}\n")
        for m in entry_starts:
            out.write(f"Match: {m.group(1)} -> {m.group(2)}\n")
