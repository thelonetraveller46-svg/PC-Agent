import pypdf
import os

filepath = 'data/knowledge/U82 Manual.pdf'
if not os.path.exists(filepath):
    print("FILE NOT FOUND")
    exit(1)

try:
    reader = pypdf.PdfReader(filepath)
    full_text = ""
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            full_text += text
    
    # CASE INSENSITIVE SEARCH
    search_term = "lost contact"
    if search_term in full_text.lower():
        print("✅ SUCCESS: Found 'Lost contact' in manual!")
        idx = full_text.lower().find(search_term)
        print("CONTEXT:")
        print(full_text[idx-100:idx+400])
    else:
        print("❌ FAILURE: Could not find 'Lost contact' in manual.")
        print(f"Total characters extracted: {len(full_text)}")
        if len(full_text) > 0:
            print("First 500 chars:")
            print(full_text[:500])
except Exception as e:
    print(f"ERROR: {e}")
