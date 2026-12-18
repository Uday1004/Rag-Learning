# Pipeline ka kaam: raw files → markdown docs → chunks → JSON file. Tumhare banaye functions ko bas ek line mein jodna hai.

# Pipeline kya hai? Ek assembly line. Har box ka kaam tum pehle hi bana chuke ho, pipeline bas unhe order mein chalati hai:

# order kuch ese hoga - Pahle raw files padho -> fir unko markdown me convert karo -> kisi bhi ek mehod se uska chunk banao -> uske baad data/chunk/{method}.json file banao




import json
from pathlib import Path
from src.chunker.chunkers import chunks_doc
from src.to_markdown import folder_to_md

def run(raw_folder_path, out_folder_path, chunk_folder_path, method="recursive"):
    
    # Box 1 + 2: collect + clean + markdown
    docs = folder_to_md(raw_folder_path, out_folder_path)
    print(f"Loaded {docs}")

    # Box 3: chunking
    chunks = chunks_doc(docs, method)
    print(f"{method}: {len(chunks)} chunks")

    # save the chunk
    out = Path(chunk_folder_path)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"chunks_{method}.json","w", encoding="utf-8") as f:
        json.dump(chunks,f,ensure_ascii=False, indent=2)
    print(f"Saved -> data/chunks/chunks_{method}.json")

if __name__=="__main__":
    raw_folder_path = "data/raw"
    out_folder_path = "data/processed"
    chunk_folder_path = "data/chunks"

    run(raw_folder_path, out_folder_path, chunk_folder_path)
