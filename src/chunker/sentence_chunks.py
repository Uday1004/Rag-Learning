import re
import json
from  src.chunker.make_chunks import make_chunks

def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s", text.strip())
    return [p for p in parts if p]

# (?<=[.!?]) ko lookbehind kehte hain — matlab ., !, ya ? ke just baad aane wali whitespace par split karo, lekin .!? ko sentence ke saath hi rehne do (delete mat karo).
#   [p for p in parts if p] → empty strings skip kar deta hai.


def sentence_chunks(text, n=5, overlap=1):
    if overlap >=n:
        raise ValueError("overlap must be smaller than n")
    sentences = split_sentences(text)
    step = n-overlap
    chunks = []
    for i in range(0,len(sentences), step):
        chunks.append(" ".join(sentences[i:i+n]))
        if i+n >= len(sentences):
            break
    return chunks

if __name__ == "__main__":
    with open("data/processed/documents.json", encoding="utf-8") as f:
        docs = json.load(f)
    
    for d in docs:
        if d["metadata"]["source"] == "report.pdf" and d["metadata"]["page"] == 2:
            doc = d
            break
    
    pieces = sentence_chunks(doc["text"], n=5, overlap=1)
    chunks = make_chunks(doc, pieces, "sentence")

    print(f"Total chunks: {len(chunks)}\n")
    for c in chunks:
        print(f"[{c['metadata']['chunk_index']}] ({len(c['text'])} chars) {c['text'][:80]!r}")
