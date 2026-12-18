import re
from collections import Counter
from src.loader.loaders import load_folder

PAGE_NUMBER = re.compile(r"(page\s*\d+(\s*(of|/)\s*\d+)?|\d{1,3}\s*(of|/)\s*\d{1,3}|\d{1,3})", re.IGNORECASE)
# re.compile pattern ko ek baar ready karke rakh leta hai (baar-baar compile nahi hota). 
# (page\s*)? = optional "Page ", \d+ = digits, (\s*(of|/)\s*\d+)? = optional " of 10" ya "/10"

def clean_text(text):
    text = text.replace("\u00a0", " ")
    # weird space normal space bana.
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    # hyphen ke just pehle wala letter (group 1), aur doosra (\w) newline ke baad wala letter (group 2). r"\1\2" dono ko wapas chipka deta hai (techni-\nque → technique).
    text = re.sub(r"[ \t]+", " ",text)
    # extra spaces aur tabs ko ek space banao (\n safe rehta hai!).

    lines = [line.strip() for line in text.split("\n")]
    lines = [l for l in lines if not PAGE_NUMBER.fullmatch(l)]
    text = "\n".join(lines)
    # Har line ke aage-peeche ke spaces hataye, phir jo line poori ki poori PAGE_NUMBER se match kare use drop kiya, aur wapas \n se jod diya.


    text = re.sub(r"\n{3,}", "\n\n", text)
    # 3 ya usse zyada \n ko max 2 \n (\n\n) banao.
    return text.strip()

#---------------------------------------------------------------------

def remove_repeated_lines(docs, min_ratio=0.5):
    # Step 1: 3 se kam pages ho toh kuch mat hatao
    if len(docs) < 3:
        return docs

    # Step 2: Har page ki FIRST aur LAST line count karo
    counts = Counter()
    for d in docs:
        lines = [l.strip() for l in d["text"].split("\n") if l.strip()]
        if lines:
            counts[lines[0]] += 1
            counts[lines[-1]] += 1

    # Step 3: Jo line 50% se zyada pages par aayi, uski list (set) banao
    limit = len(docs) * min_ratio
    repeated = {line for line, n in counts.items() if n > limit}

    # Step 4: Har page me se wo repeated lines delete kar do
    for d in docs:
        kept = [l for l in d["text"].split("\n") if l.strip() not in repeated]
        d["text"] = "\n".join(kept)
    return docs

# -------------------------------------------------

def clean_docs(docs):
    # Shallow copy banao taaki original raw_docs mutate na ho (JS me {...d} jaisa)
    docs = [d.copy() for d in docs]

    # 1. PDF docs ko source filename ke hisaab se group karo
    pdf_groups = {}
    for d in docs:
        if d["metadata"].get("file_type") == "pdf":
            src = d["metadata"]["source"]
            pdf_groups.setdefault(src, []).append(d)

    # 2. Har PDF ke pages par alag se repeated header/footer hatao
    for pdf_pages in pdf_groups.values():
        remove_repeated_lines(pdf_pages)

    # 3. Ab saare docs par clean_text chalao aur metadata preserve rakho
    cleaned = []
    for d in docs:
        text = clean_text(d["text"])
        if text:
            cleaned.append({
                "text": text,
                "metadata": d["metadata"],
            })
    return cleaned

# --------------------------------------------------------



if __name__ == "__main__":
    # messy_text = "Page 1\n\nRAG   is a  techni-\nque.\n\n\n\n\nIt uses   data.\n12\n"
    # print(repr(clean_text(messy_text)))

    #---------------------------------------------------------------

    # sample_pages = [
    # {"text": "ACME Header\nHello world\nACME Footer"},
    # {"text": "ACME Header\nRAG is good\nACME Footer"},
    # {"text": "ACME Header\nPython rocks\nACME Footer"},
    # {"text": "ACME Header\nThe end"},
    # ]

    # for p in remove_repeated_lines(sample_pages):
    #     print(repr(p["text"]))

    #---------------------------------------------------------------

    raw_docs = load_folder("data/raw")
    clean_docs = clean_docs(raw_docs)

    print(f"Docs: {len(raw_docs)} -> {len(clean_docs)}\n")
    for before, after in zip(raw_docs, clean_docs):
        m = before["metadata"]
        print(f"{m['source']:<32} page={str(m['page']):<4} after_text={str(after["text"])} {len(before['text']):>5} -> {len(after['text']):>5} chars")