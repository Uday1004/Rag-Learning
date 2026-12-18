# The thing we are doin is already handle by the library which is called RAGAS this is the python library to test or evaluate how rag pipeline retrieve good answer
# This is just for learning.

# ============================================================
# RETRIEVAL EVALUATION: search kitni achhi hai, NUMBER se naapo
# ============================================================
# questions.json = answer key (har sawaal + uska jawab kahan hai)
# Har sawaal pe search chalao -> dekho sahi chunk top-k mein aaya ya nahi
#   Hit rate = kitne sawaalon ka jawab top-k mein mila   (e.g. 8/10 = 0.8)
#   MRR      = jawab kitna UPAR aaya, average mein        (1st = 1.0, 2nd = 0.5, 3rd = 0.33, miss = 0)
# ============================================================

import json
from src.retrieval.retrieve import retrieve


# ------------------------------------------------------------
# Ek chunk ka metadata, ek answer key se milta hai ya nahi?
# ------------------------------------------------------------
def is_match(meta, expected):
    # meta     = chunk ka metadata   e.g. {"source": "report.pdf", "page": 6, "chunk_index": 1, ...}
    # expected = answer key          e.g. {"source": "report.pdf", "page": 6}
    # Rule: expected ki HAR key, meta mein bhi same honi chahiye

    for key in expected:
        if meta.get(key) != expected[key]:
            return False        # ek bhi key alag -> match nahi
    return True                 # saari keys same -> match

    # Short version (same kaam):
    # return all(meta.get(k) == v for k, v in expected.items())


# ------------------------------------------------------------
# Answer key ki list mein se KOI BHI ek match ho jaaye to sahi
# ------------------------------------------------------------
def is_any_match(meta, expected_list):
    # expected_list e.g. [{"source": "report.pdf", "page": 6}, {"source": "report.docx"}]
    # Handbook PDF aur DOCX dono mein hai -> dono mein se koi bhi aa jaaye to sahi

    for expected in expected_list:
        if is_match(meta, expected):
            return True         # ek mil gaya -> bas
    return False                # koi nahi mila

    # Short version (same kaam):
    # return any(is_match(meta, e) for e in expected_list)


# ------------------------------------------------------------
# Saare sawaal chalao -> hit rate + MRR
# ------------------------------------------------------------
def evaluate(questions, k=5):
    hits = 0          # kitne sawaalon ka jawab top-k mein mila
    rr_sum = 0.0      # har sawaal ka (1 / rank) jodte jao -> MRR ke liye

    for q in questions:
        # 1. Search chalao -> top k chunks
        results = retrieve(q["question"], k)

        # 2. Upar se neeche dekho: sahi chunk PEHLI BAAR kis number pe aaya?
        rank = None           # None = abhi tak nahi mila
        position = 1          # 1st result se shuru
        for r in results:
            if is_any_match(r["metadata"], q["expected"]):
                rank = position
                break         # mil gaya -> aage dekhne ki zaroorat nahi
            position = position + 1

        # Short version (same kaam):
        # for i, r in enumerate(results, start=1):
        #     if any(is_match(r["metadata"], e) for e in q["expected"]):
        #         rank = i
        #         break

        # 3. Score jodo
        if rank is not None:
            hits = hits + 1
            rr_sum = rr_sum + (1 / rank)       # 1st -> 1.0, 2nd -> 0.5, 3rd -> 0.33 ...
            print(f"  rank {rank}: {q['question']}")
        else:
            print(f"  MISS  : {q['question']}")  # top-k mein nahi mila -> 0

    # 4. Average nikaalo
    total = len(questions)
    hit_rate = round(hits / total, 3)    # round(..., 3) -> 3 decimal tak
    mrr = round(rr_sum / total, 3)

    return {"hit_rate": hit_rate, "mrr": mrr}


if __name__ == "__main__":
    # Answer key padho
    with open("data/eval/questions.json", encoding="utf-8") as f:
        questions = json.load(f)

    # Score nikaalo (top 5 mein dekho)
    scores = evaluate(questions, k=5)
    print(scores)
