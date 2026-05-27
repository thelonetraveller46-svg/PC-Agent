import pypdf
import os

def examine_remote_manual():
    filepath = "./data/knowledge/Remote Manual.pdf"
    print(f"Examining {filepath}...")
    try:
        reader = pypdf.PdfReader(filepath)
        # Scan first 20 pages for model names
        for i in range(min(20, len(reader.pages))):
            text = reader.pages[i].extract_text()
            print(f"--- PAGE {i+1} ---")
            # Look for typical remote patterns from user's list
            for model in ["MTA1", "M1", "AT1", "RA", "FS"]:
                if model.lower() in text.lower():
                    print(f"Found match for {model} on page {i+1}")
                    # Show context
                    idx = text.lower().find(model.lower())
                    print(text[max(0, idx-100):min(len(text), idx+300)])
                    print("-" * 20)
    except Exception as e:
        print(f"Error reading PDF: {e}")

if __name__ == "__main__":
    examine_remote_manual()
