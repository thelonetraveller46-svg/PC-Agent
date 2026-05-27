"""Write error table analysis to a viewable file."""
import sys, os, re, io
sys.path.append(os.getcwd())

import pypdf

pdf_path = os.path.join("data", "knowledge", "U82 Manual.pdf")
reader = pypdf.PdfReader(pdf_path)

output_lines = []

# Find the full text block around "Lost contact"
full_text = ""
for page in reader.pages:
    t = page.extract_text() or ""
    full_text += t + "\n"

idx = full_text.find("Lost contact")
if idx > 0:
    block = full_text[max(0,idx-800):idx+800]
    safe_block = block.encode('ascii', 'replace').decode('ascii')
    output_lines.append("=== TEXT AROUND 'Lost contact' ===")
    output_lines.append(safe_block)
    output_lines.append("")

# Also find error code table header location
idx2 = full_text.find("10.1.1 Error code descriptions")
if idx2 > 0:
    block2 = full_text[idx2:idx2+3000]
    safe2 = block2.encode('ascii', 'replace').decode('ascii')
    output_lines.append("=== TEXT AFTER '10.1.1 Error code descriptions' (3000 chars) ===")
    output_lines.append(safe2)

with open("scripts/error_table_analysis.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(output_lines))

print("Done - wrote to scripts/error_table_analysis.txt")
