# ============================================================
# NUMPY STORE: apna khud ka chhota "vector DB" (sirf samajhne ke liye)
# ============================================================
# Vector DB (Chroma) andar yahi 2 kaam karta hai:
#   1. SAVE  : saare chunk vectors ek jagah rakhna        -> load_store
#   2. SEARCH: sawaal ke vector se sabse milte-julte chunks -> search_numpy
#
# Production mein ye haath se koi nahi likhta, Chroma/pgvector use karte hain.
# Ye file sirf ye dikhane ke liye hai ki andar koi magic nahi hai.
# (Core maths baad mein seekhenge, abhi bas flow samajh lo.)
# ============================================================

from src.config import QUERY_PREFIX
from src.embedding.embedder import embed_texts
import numpy as np      # numbers ki lambi lists pe tez maths (bina loop)
import json


# ------------------------------------------------------------
# 1. SAVE / LOAD: saare vectors ko ek table mein rakhna
# ------------------------------------------------------------
def load_store(path):
    # Day 16 wali file padho: {"model", "dim", "count", "chunks": [...]}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    # Sirf chunks ki list lo (har chunk = text + metadata + embedding)
    chunks = data["chunks"]

    # Har chunk ka sirf "embedding" nikaalo -> sabko ek TABLE (matrix) bana do
    #   har ROW = ek chunk ka vector
    #   shape = (148 chunks, 768 numbers)
    #   float32 = kam memory mein numbers rakhna
    matrix = np.array([c["embedding"] for c in chunks], dtype=np.float32)

    # NORMALIZE: har row ki "length" 1 kar do
    #   Kyun? Meaning vector ki DIRECTION mein hoti hai, size mein nahi.
    #   Length 1 hone ke baad similarity nikalna sirf "@" (dot product) reh jaata hai -> fast
    #   axis=1        -> har row ki length ALAG nikaalo
    #   keepdims=True -> har row apni hi length se divide ho
    matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)

    # chunks -> result mein text/metadata dikhane ke liye
    # matrix -> search (maths) ke liye
    return chunks, matrix


# ------------------------------------------------------------
# 2. SEARCH: sawaal ke sabse paas wale k chunks dhoondo
# ------------------------------------------------------------
def search_numpy(query_vec, chunks, matrix, k=3):
    # Sawaal ke vector ko bhi numpy array banao aur normalize karo (chunks jaisa)
    q = np.array(query_vec, dtype=np.float32)
    q = q / np.linalg.norm(q)

    # Har chunk ka score EK LINE mein (148 scores, bina loop)
    #   score high = chunk sawaal se zyada milta-julta
    scores = matrix @ q

    # Sabse high score wale k chunks ki positions
    #   argsort chhote -> bade sort karta hai, isliye "-scores" se ulta kiya
    #   [:k] -> sirf top k
    top = np.argsort(-scores)[:k]

    # Har top position ke liye: text + metadata + score
    #   float(...) -> numpy number ko normal Python number banao
    return [
        {"text": chunks[i]["text"], "metadata": chunks[i]["metadata"], "score": float(scores[i])}
        for i in top
    ]


# ------------------------------------------------------------
# TEST
# ------------------------------------------------------------
if __name__ == "__main__":
    # 1. Saare vectors load karo
    chunks, matrix = load_store("data/embeddings/emb_recursive.json")
    print("Matrix shape:", matrix.shape)          # (148, 768) aana chahiye

    # 2. Sawaal ko vector mein badlo
    #    QUERY_PREFIX sawaal pe (chunks pe DOC_PREFIX laga tha) - model same, prefix alag
    #    [0] -> ek sawaal bheja, to ek vector wapas lo
    question = "How many days of notice do I need to give?"
    qvec = embed_texts([QUERY_PREFIX + question])[0]

    # 3. Search karo aur top 3 results dikhao
    for r in search_numpy(qvec, chunks, matrix):
        m = r["metadata"]
        # score | file | page | text ke pehle 70 chars
        print(f"{r['score']:.3f}  {m['source']} p.{m.get('page')}  {r['text'][:70]!r}")
