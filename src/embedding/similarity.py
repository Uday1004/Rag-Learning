from src.config import QUERY_PREFIX
from src.config import DOC_PREFIX
import numpy as np 
from src.embedding.embedder import embed_texts

def compare(a,b):
    a,b = np.array(a), np.array(b)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
    # Cosine batata hai ki do vectors ek hi direction mein point karte hain ya nahi:
        # 1.0 = bilkul same matlab
        # 0 = koi rishta nahi
    # a @ b = dot product (kal numpy mein dekha tha)
    # np.linalg.norm(a) = vector ki length. Dot product ko dono lengths se divide karte hain, taaki sirf direction compare ho, size nahi.
    # float(...) numpy ke number ko normal Python number mein badalta hai, taaki print karna aasaan ho.

if __name__=="__main__":
    # texts = [
    #     "Salary is paid on the last working day of every month.",
    #     "papa me bahar khelne jaa raha hu",
    #     "When will I get my salary?",
    #     "salary kab milegi?",
    # ] 

    # vectors = embed_texts(texts)

    # for i in range(1, len(texts)):

    #     print(f"{compare(vectors[0], vectors[i]):.3f}  {texts[i]}")
        # Test: pehla sentence (salary ka jawab) baaki teen se compare hota hai.
        # .3f ek format code hai. Matlab: number ko decimal ke baad sirf 3 digit tak dikhao.

        # Ranking by ouput
        # 0.661  When will I get my salary?
        # 0.559  salary kab milegi?
        # 0.380  papa me bahar khelne jaa raha hu?

        # --------------------------------------------------------------------------------
        # prefixes add now - 

        doc = "Salary is paid on the last working day of every month."
        questions = [
            "papa me bahar khelne jaa raha hu",
            "When will I get my salary?",
            "salary kab milegi?",
        ]

        texts = [DOC_PREFIX + doc] + [QUERY_PREFIX + q for q in questions]
        vecs = embed_texts(texts)

        for i,q in enumerate(questions,start=1):
            print(f"{compare(vecs[0], vecs[i]):.3f} {q}")


