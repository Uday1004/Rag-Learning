# ============================================================
# RETRIEVE: sawaal -> sabse sahi chunks (RAG ka "R")
# ============================================================
# Search ke 3 kaam ek function mein band:
#   1. sawaal pe QUERY_PREFIX lagao
#   2. sawaal ko vector banao (same model jo chunks ke liye use hua: nomic)
#   3. Chroma se top-k milte-julte chunks lo
# Week 4 mein LLM bas retrieve("sawaal") call karega.
# ============================================================

from src.store.chroma_store import search_chroma
from src.config import QUERY_PREFIX
from src.embedding.embedder import embed_texts





def retrieve(query, k=5, collection="chunks_recursive", where=None):
    # query      = user ka sawaal (normal text)
    # k          = kitne chunks chahiye (production mein 3-5, taaki sahi jawab top-k mein aa jaaye)
    # collection = Chroma ki kaunsi table mein dhoondhna hai
    # where      = metadata filter (optional), e.g. {"source": "report.pdf"}
    #              retrieve khud kuch nahi karta, bas search_chroma ko aage pass karta hai

    # Sawaal -> vector
    #   QUERY_PREFIX: sawaal pe "search_query: " (chunks pe "search_document: " laga tha)
    #   [ ... ]     : embed_texts list leta hai, isliye ek sawaal bhi list mein bheja
    #   [0]         : list mein 1 vector (768 numbers) aaya, usko bahar nikaala
    query_vec = embed_texts([QUERY_PREFIX + query])[0]

    # Chroma se top-k chunks -> [{"text", "metadata", "score"}, ...]
    return search_chroma(query_vec,collection,k, where)


def show(results):
    # Results ko saaf tarike se print karo
    # enumerate(..., start=1) -> numbering 1 se shuru (1., 2., 3. ...)
    for i, r in enumerate(results, start=1):
        m = r["metadata"]

        # Chunk kahan se aaya:
        #   PDF   -> page number  ("p.6")
        #   Excel -> sheet ka naam ("Furniture")
        #   baaki -> kuch nahi ("")
        # "page" in m: clean_metadata ne None page hata diya tha, isliye pehle check karo ki key hai ya nahi
        where = f"p.{m['page']}" if "page" in m else m.get("sheet", "")

        # rank | score (3 decimal) | file | page/sheet | text ke pehle 100 chars
        print(f"{i}. {r['score']:.3f}  {m['source']} {where}  {r['text'][:100]!r}")


# ------------------------------------------------------------
# "I don't know" rule: kamzor chunks phenk do
# ------------------------------------------------------------
# Search HAMESHA k results deta hai, chahe jawab data mein ho hi na
# ("capital of France?" pe bhi 5 chunks aa jaayenge). LLM unse jawab gadh dega (hallucination).
# Isliye minimum score rakho: usse neeche wale chunks hatao.
# 0.6 sirf andaza hai -> har model ka scale alag hota hai, test karke tay karo.
MIN_SCORE = 0.6

def retrieve_good(query, k=5, **kwargs):
    # **kwargs = baaki named arguments (jaise where=...) jaise ke taise retrieve ko aage bhej do
    #            JS: function f(q, k, ...rest) { retrieve(q, k, ...rest) }
    results = retrieve(query, k, **kwargs)

    # Sirf achhe score wale rakho (JS: results.filter(r => r.score >= MIN_SCORE))
    # Khaali list = "pata nahi" -> galat jawab se kahin behtar
    return [r for r in results if r["score"] >= MIN_SCORE]


if __name__ == "__main__":
    # Test: 1 sahi sawaal (jawab data mein hai) + 2 bekaar sawaal (data mein nahi)
    # Note: where filter yahan nahi lagaya -> ek file ko code mein hardcode karke chhodna production mein galat hai
    for q in ["how many days of notice period?","when is the salary paid in month?", "What is the capital of France?", "How to bake a cake?"]:
        print(f"\n>>> {q}")
        results = retrieve_good(q)
        # results khaali nahi -> dikhao, khaali -> "I don't know"
        show(results) if results else print("No answer found....")
