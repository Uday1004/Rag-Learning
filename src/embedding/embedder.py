from pathlib import Path
import requests
from src.config import OLLAMA_URL, EMBED_MODEL, DOC_PREFIX


def embed_texts(texts, model=EMBED_MODEL):
    res = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model":model, "input":texts},
        timeout=(5, 120)
        # timeout=120: VM band ho to script hamesha ke liye atki na rahe, 120 second baad error de de.
    )
    res.raise_for_status()
    # raise_for_status(): server ne error diya (404, 500) to yahin ruk jao. JS mein if (!res.ok) throw ....
    return res.json()["embeddings"]
    # ["embeddings"]: response mein se vectors ki list nikaalo.


def embed_chunks(chunks, batch_size=32, prefix=DOC_PREFIX):
    out = []
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        vectors = embed_texts([prefix + c["text"] for c in batch])
        # text nikalo, prefix lagao + embbed karo. 
        for c, v in zip(batch, vectors):
            # zip() is used to run or print the 2 lists at the same time in parallal
            out.append({**c, "embedding": v})
        print(f"  embedded {min(start + batch_size, len(chunks))}/{len(chunks)}")
    return out
    # texts nikaalo → vectors lao → har chunk ke saath uska vector jodo → progress print karo


def save_embeddings(chunks,path):
    data = {
        "model":EMBED_MODEL,
        "dim":len(chunks[0]['embedding']),
        "count":len(chunks),
        "chunks":chunks
    }

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False)


if __name__ == "__main__":
    # vectors = embed_texts(["When is salary paid?"])
    # v = vectors[0]
    # print("Length:", len(v))
    # print("First 5:", v[:5])

    # ------------------------------------------------------------------------

    import json, time
    with open("data/chunks/chunks_recursive.json", encoding="utf-8") as f:
        chunks = json.load(f)
    
    t0 = time.perf_counter()
    # execution time naapne ke liye, JS ka performance.now() jaisa.

    embedded = embed_chunks(chunks)
    print(f"Embedded {len(embedded)} chunks in {time.perf_counter() - t0:.1f}s")
    print("Keys:", list(embedded[0].keys()))

    first = embedded[0]
    print("Text:", first["text"][:60])
    print("Vector length:", len(first["embedding"]))
    print("First 5 numbers:", first["embedding"][:5])

    #-------------------------------------------------------------------------

    save_embeddings(embedded, "data/embeddings/emb_recursive.json")
    print("Saved -> data/embeddings/emb_recursive.json")
    # yaha hum embeddding store kar rhe he, 




