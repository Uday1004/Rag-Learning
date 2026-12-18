# ============================================================
# METHOD 4: RECURSIVE CHUNKING (Day 13)
# ============================================================
# Problem jo ye solve karta hai:
#   - Fixed-size  -> size limit pakki, lekin words/sentences beech se kat jaate hain
#   - Paragraph   -> cut achhi jagah, lekin ek bada paragraph = ek bada chunk (limit toot jaati hai)
#   - Recursive   -> DONO ka best: size limit hamesha follow + cut sabse achhi jagah pe
#
# Idea: "chaaku ka set" (SEPARATORS), sabse saaf cut se sabse rough cut tak.
#   Pehle sabse achha chaaku chalao. Koi piece phir bhi bada hai?
#   To SIRF us piece ko dobara isi function mein bhejo, agle (rough) chaaku ke saath.
#   Function khud ko call kare = RECURSION.
#
# Ye LangChain ke RecursiveCharacterTextSplitter ka simple version hai. Andar koi magic nahi.
# ============================================================

from src.chunker.make_chunks import make_chunks
import json
# Chaaku ka set: nicest -> roughest
#   "\n\n" = paragraph ke beech      🟢 best (idea poora rehta hai)
#   "\n"   = line ke beech           🟢 list items, table rows
#   ". "   = sentence ke beech       🟡 ok
#   " "    = word ke beech           🟠 rough
#   ""     = kisi bhi character pe   🔴 last option (hard cut)
SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def recursive_chunks(text, max_chars=500, separator=SEPARATORS):
    # Input : text (string), max_chars (limit), separator (bache hue chaaku ki list)
    # Output: HAMESHA list of strings (baaki saare chunkers ki tarah)

    # ---------- PART A: STOP RULES (recursion ko rokne wale) ----------

    # Stop rule 1: text already chhota hai -> jaisa hai waisa return
    # (list mein wrap karke, kyunki function ka contract = list return karna)
    if len(text) <= max_chars:
        return [text]

    # List ko "pehla + baaki" mein todo
    #   sep  = abhi wala chaaku          e.g. "\n\n"
    #   rest = agle chaaku (backup)      e.g. ["\n", ". ", " ", ""]
    # JS: const [sep, ...rest] = separator
    sep, rest = separator[0], separator[1:]

    # Stop rule 2: chaaku khatam -> hard cut har max_chars pe (fixed-size jaisa, bina overlap)
    # range(0, len, max_chars) = 0, 500, 1000, ...
    if sep == "":
        return [text[i:i + max_chars] for i in range(0, len(text), max_chars)]

    # Ye separator text mein hai hi nahi -> is chaaku ka faayda nahi, agla chaaku try karo
    # JS: if (!text.includes(sep)) ...
    # Har call mein "rest" chhota hota jaata hai -> ek din "" tak pahunchega -> stop rule 2
    if sep not in text:
        return recursive_chunks(text, max_chars, rest)

    # ---------- PART B: SPLIT + MERGE (asli kaam) ----------
    # Yahan pahunche matlab: text bada hai AUR sep usme maujood hai

    chunks = []      # final result (saare chunks yahan jaayenge)

    current = ""     # "bag" = ab tak joda hua text (abhi khali)

    # text.split(sep) separator ko HATA deta hai:
    #   "A\n\nB".split("\n\n") -> ["A", "B"]
    # Isliye merge karte waqt sep wapas beech mein jodte hain (candidate mein)
    for piece in text.split(sep):

        # candidate = "agar ye piece bag mein daal doon to bag kaisa dikhega?" (sirf TRY, abhi badla nahi)
        #   bag mein kuch hai -> current + sep + piece   ("Hello." + "\n\n" + "How are you?")
        #   bag khali hai     -> sirf piece              (warna shuru mein faltu sep lag jaata)
        # JS: const candidate = current ? `${current}${sep}${piece}` : piece
        # current = bag (ab tak ka text), piece = agla tukda (paragraph/line/sentence/word, sep pe depend)
        candidate = f"{current}{sep}{piece}" if current else piece

        if len(candidate) <= max_chars:
            # ✅ Fit ho gaya -> bag mein jod do
            current = candidate
        else:
            # ❌ Fit nahi hua -> bag full

            # 1. Purana bag save karo (agar khali nahi hai)
            if current:
                chunks.append(current)

            # 2. Ab naye piece ka kya karein?
            if len(piece) > max_chars:
                # Piece AKELA hi limit se bada hai -> RECURSION
                # Sirf is piece ko agle chaaku (rest) ke saath dobara todo
                # extend (append nahi): kyunki recursive_chunks LIST deta hai
                #   append(["a","b"]) -> [..., ["a","b"]]  ❌ list ke andar list
                #   extend(["a","b"]) -> [..., "a", "b"]   ✅  (JS: chunks.push(...result))
                chunks.extend(recursive_chunks(piece, max_chars, rest))
                current = ""          # bade piece ke tukde save ho gaye, bag khali se shuru
            else:
                # Piece fit hota hai -> naya bag isi piece se shuru
                current = piece

    # Loop khatam: aakhri bag save karna mat bhoolna!
    if current:
        chunks.append(current)
    return chunks

# Dry run (dimaag mein chalao)
# max_chars = 20, text = "Hi there.\n\nThis paragraph is way too long for twenty"

# Text 20 se bada hai, aur \n\n usme hai, to split karo → ["Hi there.", "This paragraph is way too long for twenty"]
# Piece 1 "Hi there." (9 chars) bag mein fit ho gaya → current = "Hi there."
# Piece 2 ko bag mein jodne se 20 se zyada ho jaata hai:
# Bag save → chunks = ["Hi there."]
# Piece 2 khud bhi 20 se bada hai, to recursive_chunks(piece2, 20, ["\n", ". ", " ", ""]) call hota hai
# Usme \n nahi hai → agla chaaku. ". " bhi nahi hai → agla chaaku. " " hai → piece2 ko words pe split karke merge karta hai
# Return → ["This paragraph is", "way too long for", "twenty"]
# extend ke baad → chunks = ["Hi there.", "This paragraph is", "way too long for", "twenty"]
# Har chunk ≤ 20 hai, aur koi word beech se nahi kata ✅

# Limitations (yaad rakhna):
#   1. Overlap nahi hai -> chunk ke end aur agle ke start ke beech ka context jud nahi paata
#   2. split(". ") pe "." gayab ho sakta hai (split separator hata deta hai, aur hum sirf BEECH mein wapas jodte hain)


if __name__=="__main__":
    # ---------- TEST: real doc (guide.md) pe chalao ----------

    # 1. documents.json padho (Day 11 ka output: 20 cleaned docs)
    doc_file = "data/processed/documents.json"
    with open(doc_file, encoding="utf-8") as f:
        docs = json.load(f)      # docs = LIST of dicts (dict nahi!)

    # 2. guide.md wala doc dhoondo
    doc = None
    for d in docs:                                   # list hai, isliye loop
        if d["metadata"]["source"] == "guide.md":
            doc = d
            break                                    # mil gaya -> aage mat dhoondo

    # 3. Text ke tukde karo -> har tukde pe metadata chipkao
    pieces = recursive_chunks(doc["text"], max_chars=500)   # list of strings
    chunks = make_chunks(doc, pieces, "recursive")           # list of {"text", "metadata"}

    # 4. Result dekho
    print(f"\n=== guide.md: {len(doc['text'])} chars -> {len(chunks)} chunks ===")
    # Har chunk ka poora text print karo (divider ke saath, taaki chunks aapas mein na milein)
    for c in chunks:
        m = c["metadata"]
        print(f"\n----- [chunk {m['chunk_index']}] ({len(c['text'])} chars) -----")
        print(c["text"])                          # poora text, \n asli new line banega
        print(f"END: {c['text'][-40:]!r}")        # last 40 chars quotes ke saath -> cut kahan hua dikhega

    # Sabse bada chunk -> 500 se bada to nahi? (JS: Math.max(...chunks.map(c => c.text.length)))
    print("\nBiggest chunk:", max(len(c["text"]) for c in chunks))
