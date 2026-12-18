# ============================================================
# METHOD 5: MARKDOWN-HEADER CHUNKING (Day 14)
# ============================================================
# Problem jo ye solve karta hai:
#   Recursive method ko headings ka pata nahi hota. Isliye heading ek chunk ke END mein
#   aur uska content agle chunk mein chala jaata tha (guide.md ka chunk 1 -> chunk 2 yaad hai?).
#   Aur akela chunk ("Up to ten days can be carried forward") apna context bhi nahi jaanta.
#
# Idea: ye asal mein paragraph_chunks wala "bag" logic hi hai. Farak sirf ek hai:
#   paragraph_chunks -> bag tab band hota hai jab SIZE max_chars se zyada ho jaaye
#   markdown_header  -> bag tab band hota hai jab NAYI HEADING aa jaaye
#
# Real-life: notebook se notes folders mein daalna
#   normal line          -> current folder mein daal do
#   "#" se shuru line    -> current folder band karo, heading ke naam se naya folder kholo
#   notebook khatam      -> aakhri folder bhi band karo (ye bhoolna nahi!)
#
# Isi wajah se Day 11 pe sab kuch Markdown mein convert kiya tha: ab PDF/DOCX mein bhi #, ##, ### hain.
# ============================================================

import json
from src.chunker.recursive_chunks import recursive_chunks


# ------------------------------------------------------------
# STEP 1: text ko headings pe todo -> sections (folders)
# ------------------------------------------------------------
def markdown_header_sections(md_text):
    # Input : poora markdown text (string)
    # Output: list of {"headers": heading ka naam, "text": us heading ke neeche ka content}

    sections = []      # saare folders (final result)
    heading = ""       # current folder ka naam (shuru mein koi heading nahi)
    lines = []         # current folder ke andar ki lines (bag)

    for line in md_text.split("\n"):            # line by line padho
        if line.startswith("#"):                # JS: line.startsWith("#")
            # ---- Nayi heading aayi -> purana folder band karke save karo ----
            body = "\n".join(lines).strip()     # lines ki list -> ek string (JS: lines.join("\n"))
            if body:                            # khali folder save mat karo (do headings ke beech kuch nahi tha)
                sections.append({"headers": heading, "text": body})

            # ---- Naya folder kholo ----
            # "## **1. About the Company**" -> "1. About the Company"
            #   lstrip("#")       -> left side ke saare # hatao
            #   replace("**", "") -> PDF wali headings mein bold markers (**) bhi aate hain, unhe hatao
            #   strip()           -> aage-peeche ke spaces hatao
            heading = line.lstrip("#").replace("**", "").strip()
            lines = []                          # naya bag khali se shuru
        else:
            # ---- Normal line -> current folder mein daal do ----
            lines.append(line)

    # Notebook khatam -> aakhri folder bhi save karo
    # (loop sirf NAYI heading aane pe save karta hai; last section ke baad koi heading nahi aati)
    # Same pattern jo paragraph_chunks ke "if current: chunks.append(current)" mein tha
    body = "\n".join(lines).strip()
    if body:
        sections.append({"headers": heading, "text": body})

    return sections


# ------------------------------------------------------------
# STEP 2: bade sections ko recursive se todo + heading har chunk pe chipkao
# ------------------------------------------------------------
# Ek section bhi bahut bada ho sakta hai (e.g. poora "Leave Policy" 3000 chars ka).
# Isliye har section ke andar recursive_chunks chalate hain -> size limit bhi pakki.
#
# Note: baaki methods sirf "pieces" (strings) dete the aur make_chunks metadata lagata tha.
# Ye method poora doc leta hai aur khud chunks banata hai, kyunki isse ek EXTRA metadata
# key ("headers") bhi jodni hai, jo make_chunks nahi karta.
def markdown_header_chunks(doc, max_chars=800):
    chunks = []
    for section in markdown_header_sections(doc["text"]):
        for piece in recursive_chunks(section["text"], max_chars):
            piece = piece.strip()
            if not piece:                       # khali tukde skip (make_chunks jaisa)
                continue

            # Heading ko chunk ke TEXT mein bhi daalo -> chunk akela bhi samajh aaye
            #   "1. About the Company\n\nSunrise Software was founded in 2014..."
            # Agar heading nahi hai (jaise notes.txt) -> sirf piece
            text = f"{section['headers']}\n\n{piece}" if section["headers"] else piece

            chunks.append({
                "text": text,
                "metadata": {
                    **doc["metadata"],                  # source, page, sheet... sab copy (JS: ...doc.metadata)
                    "headers": section["headers"],      # NEW: ye chunk kis heading ke neeche hai
                    "chunk_index": len(chunks),         # 0, 1, 2... (abhi tak kitne chunks bane = agla index)
                    "method": "markdown_header",
                },
            })
    return chunks


# Limitations (yaad rakhna):
#   1. Sirf apni heading pata hai, poora path nahi.
#      "Sick text." ko "Sick Leave" pata hai, lekin ye nahi ki wo "Handbook > Leave Policy" ke andar hai.
#      Upgrade (baad mein): path = path[:level - 1] + [heading]   -> "Handbook > Leave Policy > Sick Leave"
#   2. Code block ke andar "# comment" ko bhi heading samajh lega (```python ... # comment ... ```).
#   3. "#hashtag" jaisi line bhi heading ban jaayegi (startswith("#") space check nahi karta).
#   4. Jis file mein headings hi nahi (notes.txt), wahan ye bas recursive jaisa kaam karega.


if __name__ == "__main__":
    

    
    # ---------- TEST 2: real doc (guide.md) ----------
    with open("data/processed/documents.json", encoding="utf-8") as f:
        docs = json.load(f)                     # LIST of docs

    doc = None
    for d in docs:
        if d["metadata"]["source"] == "guide.md":
            doc = d
            break

    chunks = markdown_header_chunks(doc, max_chars=800)
    print(f"\n=== guide.md: {len(doc['text'])} chars -> {len(chunks)} chunks ===")
    for c in chunks:
        m = c["metadata"]
        print(f"[{m['chunk_index']}] ({len(c['text'])} chars) headers={m['headers']!r}")
        print(f"     {c['text'][:80]!r}")
