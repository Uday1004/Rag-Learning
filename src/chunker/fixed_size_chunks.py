import json
from src.chunker.make_chunks import make_chunks

# method 1 - fixed_size_chunks(text, size=500, overlap=50)

# Example: size=10, overlap=3  →  step = 10 - 3 = 7
# text:   "ABCDEFGHIJKLMNOPQRST"   (length = 20)

# start=0 : text[0:10]  → "ABCDEFGHIJ"
# start=7 : text[7:17]  → "HIJKLMNOPQ"   ("HIJ" repeat hua = overlap)
# start=14: text[14:24] → "OPQRST"       (end tak pahunch gaya → break!)

def fixed_size_chunks(text, size=500, overlap=50):
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")  # warna step=0 hoga aur infinite loop banega

    chunks = []
    step = size - overlap  # har baar window itne chars aage khiskegi (e.g. 500 - 50 = 450)
    start = 0
    while start < len(text):
        chunks.append(text[start:start + size])  # start se size chars tak ka tukda kato
        if start + size >= len(text):
            break  # end tak pahunch gaye, ab faltu duplicate overlap chunk mat banao
        start += step  # next chunk ke liye start aage badhao
    return chunks

if __name__ == "__main__":
    doc_path = "data/processed/documents.json"
   
    with open(doc_path, encoding="utf-8") as f:
        docs = json.load(f)

    for d in docs:
        if d["metadata"]["source"] == "report.pdf" and d["metadata"]["page"] == 2:
            doc = d
            break
        
    pieces = fixed_size_chunks(doc['text'], size=500, overlap=50)
    chunks = make_chunks(doc,pieces,"fixed_chunk")

    print(f"Total chunks: {len(chunks)}\n")
    for c in chunks:
        print(f"[{c['metadata']['chunk_index']}] ({len(c['text'])} chars) {c['text'][:80]!r}")


# fixed_size_chunks blind hota hai — wo sirf 500 characters ginta hai, use word, sentence, ya table ki koi samajh nahi hoti. Yahi dekhne ke liye humne Method 1 chalaya tha!

