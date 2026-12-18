import chromadb
import json
CHROMA_PATH = "data/chroma"

# first we clean the metadata because chorma did not accept none and list/dict value, it needs normal value
def clean_metadata(meta):
    out = {}
    for k,v in meta.items():
        if v is None:
            continue
        if isinstance(v, (str,int,float,bool)):
            out[k] = v
        else:
            out[k] = json.dumps(v)
    return out
# this is the part 1 of it first clean the meta data -----------------------------------

# "Dekho, Chroma mein har chunk ka ek pakka naam (ID) hona chahiye,
def make_id(meta):
    where = meta.get("page") or meta.get("sheet") or "all"
    # "Pehle page dekho. Page nahi hai to sheet dekho. Wo bhi nahi hai to "all" likh do."
    return f"{meta['source']}::{where}::{meta['chunk_index']}"

# source  ::  kahan se  ::  chunk number
# report.pdf :: 11      :: 0

# this is the part 2 of it, label/id the data -----------------------------------

# get_collection - chroma ki table open karna 
# "Isse aise socho: Chroma ek almirah hai, aur collection uske andar ki ek drawer."

def get_collection(col_name):
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    # "Chroma se connect karo, aur data data/chroma/ folder mein disk pe rakho."
    return client.get_or_create_collection(name=col_name, metadata={"hnsw:space": "cosine"}) #
    # get_or_create = "chunks_recursive" naam ki collection hai to kholo, nahi hai to nayi bana do. Pehli baar bhi chalega, dusri baar bhi. #
    # Collection = SQL ki table / MongoDB ka collec    # tion
    # "hnsw:space": "cosine" = "chunks cosine karte waqt cosine use karna" (Day 15 wala). Default kuch aur hota hai, isliye ye zaroor likhna hai. Ye setting collection banate waqt hi fix ho jaati hai, baad mein nahi badalti.

# this is the part 3 of it, data ki table ko open karne wala -----------------------------------

def index_chunks(chunks, col_name):
    col = get_collection(col_name)

    # upsert = update + insert
    col.upsert(
        ids = [make_id(c["metadata"]) for c in chunks], ## roll numbers
        embeddings=[c["embedding"] for c in chunks],  # vectors (768 numbers)
        documents=[c["text"] for c in chunks],  # asli text
        metadatas=[clean_metadata(c["metadata"]) for c in chunks], # saaf metadata
    )
    return col
# this is the part 4 of it, data ki table me data ko dalna id bana kar or use clean karke -----------------------------------


# ------------------------------------------------------------
# SEARCH: sawaal ke vector se sabse milte-julte k chunks dhoondo
# ------------------------------------------------------------
def search_chroma(query_vec, name,k=3, where=None):
    # where = metadata FILTER (SQL ke WHERE jaisa)
    #   None (default)                       -> koi filter nahi, saare 148 chunks mein search
    #   {"source": "report.pdf"}             -> sirf report.pdf ke chunks
    #   {"source": {"$ne": "report.docx"}}   -> report.docx ko CHHOD ke sab ($ne = not equal)
    #   {"sheet": "Furniture"}               -> sirf Furniture sheet
    # Chroma pehle filter lagata hai, PHIR bache hue chunks mein meaning se top-k dhoondhta hai

    # 1. Table (collection) kholo, e.g. "chunks_recursive"
    col = get_collection(name)

    # 2. Chroma se pucho: "is vector ke sabse paas wale k chunks do"
    #    query_embeddings = sawaal ka vector (list mein, kyunki Chroma ek saath kai sawaal le sakta hai)
    #    n_results        = kitne result chahiye (top k)
    #    where            = upar wala filter, Chroma ko aage bhej diya
    #    Note: query_texts nahi use kiya, kyunki wo Chroma ka apna model use karta -> model same hona zaroori hai
    res = col.query(query_embeddings=[query_vec], n_results=k, where=where)

    # 3. res aisa dikhta hai (list ke andar list):
    #    {"documents": [["text1", "text2"]],
    #     "metadatas": [[{page 4}, {page 11}]],
    #     "distances": [[0.287, 0.289]]}
    #    [0] -> humne EK sawaal bheja tha, to uski list nikaalo
    #
    # 4. zip -> teeno lists ko jodi mein chalao: (text, metadata, distance) har chunk ke liye
    # 5. score = 1 - distance
    #    Chroma distance deta hai (chhota = paas), hum score chahte hain (bada = behtar)
    #    e.g. distance 0.287 -> score 0.713
    # Result shape numpy_store jaisa hi: [{"text", "metadata", "score"}, ...]
    # JS: res.documents[0].map((t, i) => ({text: t, metadata: res.metadatas[0][i], score: 1 - res.distances[0][i]}))
    return [
        {"text": t, "metadata": m, "score": 1 - d}
        for t, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]



if __name__ == "__main__":
    # with open("data/embeddings/emb_recursive.json", encoding="utf-8") as f:
    #     data = json.load(f)
    # col = index_chunks(data["chunks"], "chunks_recursive")
    # print("Chunks in Chroma:", col.count())

    from src.config import QUERY_PREFIX
    from src.embedding.embedder import embed_texts

    question = "What is the notice period when an employee resigns?"
    qvec = embed_texts([QUERY_PREFIX + question])[0]

    for r in search_chroma(qvec, "chunks_recursive"):
        m = r["metadata"]
        print(f"{r['score']:.3f}  {m['source']} p.{m.get('page')}  {r['text'][:200]!r}")

