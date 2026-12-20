import json
import re
from rank_bm25 import BM25Okapi

def tokenize(text):
    text = text.lower()
    word = re.findall(r"\w+", text)
    return word

#-----------------------------------------------------

def build_bm25(chunks):
    tokenized = []
    
    for c in chunks:
        tokenized.append(tokenize(c['text']))
    return BM25Okapi(tokenized)

#-------------------------------------------------------

def get_score(result):
    return result['score']
#-------------------------------------------------------

def search_bm25(query, chunks, bm25, k=5):
    score = bm25.get_scores(tokenize(query))

    results = []
    for i in range(len(chunks)):
        results.append({
            "text": chunks[i]["text"],
            "metadata": chunks[i]["metadata"],
            "score":float(score[i]),
        })
    
    results.sort(key=get_score, reverse=True)
    return results[:k]

if __name__=="__main__":

    # docs = [
    #     "Salary is paid on the last working day of every month.",
    #     "FUR-002 Ergonomic Chair price is 18500.",
    #     "Employees can start their day between 8:30 and 10:30.",
    # ]

    # tokenize_doc = []

    # for d in docs:
    #     tokenize_doc.append(tokenize(d))
    
    # bm25 = BM25Okapi(tokenize_doc)

    # question = "price of FUR-002"
    # scores = bm25.get_scores(tokenize(question))

    # for i in range(len(docs)):
    #     print(round(scores[i], 3), docs[)

    with open("data/chunks/chunks_recursive.json", encoding="utf-8") as f:
        chunks  = json.load(f)

        bm25 = build_bm25(chunks)

        questions = ["What is the price of FUR-002?", "salary kab milti hai?"]
        for q in questions:
            print("\n>>>", q)
            for r in search_bm25(q, chunks, bm25, k=3):
                print(round(r["score"], 2), r["metadata"]["source"], repr(r["text"][:70]))


