import re
from rank_bm25 import BM25Okapi

def tokenize(text):
    text = text.lower()
    word = re.findall(r"\w+", text)
    return word

if __name__=="__main__":

    docs = [
        "Salary is paid on the last working day of every month.",
        "FUR-002 Ergonomic Chair price is 18500.",
        "Employees can start their day between 8:30 and 10:30.",
    ]

    tokenize_doc = []

    for d in docs:
        tokenize_doc.append(tokenize(d))
    
    bm25 = BM25Okapi(tokenize_doc)

    question = "price of FUR-002"
    scores = bm25.get_scores(tokenize(question))

    for i in range(len(docs)):
        print(round(scores[i], 3), docs[i])

