# make_chunks(doc, pieces, method) function

# what this function does ? - 
# Maan lo aapne ek document ke 3 tukde (strings) kar diye. Lekin abhi un tukdon ke paas naam-pata (metadata) nahi hai — agar wo akela tukda kahin milega, toh pata hi nahi chalega ki wo report.pdf ke page 2 se aaya hai ya notes.txt se!
# make_chunks ka kaam sirf har tukde ke upar metadata chipkana hai

# it takes 3 argument - doc, pieces, method
# doc - kis doument se ye aaya he, humare case me documents.json file taki waha se metadata nikal se
# pieces - chunker (koi bhi chunking method) text ke tukde karke dega un tukdo par make_chunks metadata apply karega
# method - ye bas ek normal argument pass he ki method kya hone wali he - "fixed", "sentence", "recursive"

import json
def make_chunks(doc, pieces, method):
    chunks = []
    for i, peice in enumerate(pieces):
        peice = peice.strip()
        if not peice:
            continue
        chunks.append({
            "text":peice,
            "metadata":{
                **doc["metadata"], # Python dict spread — JS me {...doc.metadata, chunk_index: i, method}. Purana source, page, sheet sab copy hota hai aur 2 nayi keys judti hain.
                "chunk_index":i,
                "method":method
            }
        })
    return chunks
    
# Lekin ek bat samjho jab code or vector db me documents.json se data put hone wala he toh .md file ki jarurat ky padi, kyu ki jo json ke text me data h wo he .md (data/processed/md/) file ka kyu ki LLM models ko markdown written text samjh aata he

if __name__ == "__main__":
    doc_path = "data/processed/documents.json"
    with open(doc_path, encoding="utf-8") as f:
        docs = json.load(f)
    
    for d in docs:
        if d["metadata"]["source"] == "report.pdf" and d["metadata"]["page"] == 2:
            doc = d
            break

    pieces = [
    "Sunrise Software was founded in 2014...",
    "Our mission is to give every small business...",
]
# pieces milne wala output he jo koi bhi chunker function dega
    
    res = make_chunks(doc, pieces,"testing" )
    print(res)