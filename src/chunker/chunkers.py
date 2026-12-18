# chunkers.py ka kaam simple hai: saare 5 methods ko ek jagah jodna, taaki ek hi function se koi bhi method saare 20 docs pe chal sake.


import json
from src.chunker.make_chunks import make_chunks
from src.chunker.fixed_size_chunks import fixed_size_chunks
from src.chunker.sentence_chunks import sentence_chunks
from src.chunker.paragraph_chunks import paragraph_chunks
from src.chunker.recursive_chunks import recursive_chunks
from src.chunker.markdown_header_chunks import markdown_header_chunks

METHODS = {
    "fixed_size":fixed_size_chunks,
    "sentence":sentence_chunks,
    "paragraph":paragraph_chunks,
    "recursive":recursive_chunks,
    "markdown_header":markdown_header_chunks
}

def chunks_doc(docs,method):
    all_chunk = []
    for doc in docs:
        if method == "markdown_header":
            # makrdown_header filal isiliye default me li he kyu ki ye hi ek akeli method doc ko pura let he or meta data chipkati he baki method "text" recieve karti he make_chunk metadata lagata he
            all_chunk.extend(markdown_header_chunks(doc))
            # you can see here, humne doc pass kiya na ki doc["text"]
        else:
            pieces = METHODS[method](doc["text"])
            all_chunk.extend(make_chunks(doc,pieces,method))
        
        # Lekin agar man lo humne markdown_header banayi hi nahi sirf, recursive tak banai toh is case me hum directly use kar skate he recursive ko kuch ese - 
        # pieces = METHODS[method](doc["text"])
        # all_chunks.extend(make_chunks(doc, pieces, method))

    return all_chunk


if __name__=="__main__":
    with open("data/processed/documents.json", encoding="utf-8") as f:
        docs = json.load(f)
    
    chunks = chunks_doc(docs, "recursive")
    print(f"{len(docs)} docs -> {len(chunks)} chunks")
    # abhi chunk nahi sirf, len print kar rahe he thats it
