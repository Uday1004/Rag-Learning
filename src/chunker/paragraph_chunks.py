# Maan lo max_chars = 10 aur paragraphs = ["AAAA", "BBBB", "CCCC"] (har ek 4 chars):

# P1 ("AAAA"): bag khali hai → current = "AAAA" (4 chars)
# P2 ("BBBB"): jodne par 4 + 4 + 2 = 10 <= 10 (+ 2 beech ke \n\n ke liye) → fit ho gaya! current = "AAAA\n\nBBBB" (10 chars)
# P3 ("CCCC"): jodne par 10 + 4 + 2 = 16 > 10 → bag full!
# Purana bag save karo: chunks.append("AAAA\n\nBBBB")
# Naya bag start karo: current = "CCCC"
# Loop khatam: aakhri bag ("CCCC") save karna mat bhoolna (if current: chunks.append(current)).

from src.chunker.make_chunks import make_chunks
import json
import re

def paragraph_chunks(text, max_chars=800):
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks =[]
    current = ''
    for p in paragraphs:
        if current and len(current) + len(p) + 2 > max_chars:
            chunks.append(current)
            current = p
        else:
            current = f"{current}\n\n{p}" if current else p 
    if current:
        chunks.append(current)
    
    return chunks

# (Ek limitation yaad rakhna: Agar akela ek paragraph hi 2000 chars ka ho, toh ye bag me akela ghus jayega aur 800 limit toot jayegi — isi cheez ko next lesson Recursive Chunking fix karega!)

if __name__== "__main__":
    doc_path = "data/processed/documents.json"
    with open(doc_path, encoding="utf-8") as f:
        docs = json.load(f)
    
    for d in docs:
        if d["metadata"]["source"] == "report.pdf" and d["metadata"]["page"] == 2:
            doc = d
            break
    
    pieces = paragraph_chunks(doc["text"], max_chars=800)
    chunks = make_chunks(doc, pieces, "paragraph")

    print(f"Total chunks: {len(chunks)}\n")
    for c in chunks:
        print(f"[{c['metadata']['chunk_index']}] ({len(c['text'])} chars) {c['text'][:80]!r}")

