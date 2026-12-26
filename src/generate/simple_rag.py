from langchain_ollama import ChatOllama
from src.config import OLLAMA_URL, LLM_MODEL
from src.retrieval.retrieve import retrieve_good

llm = ChatOllama(model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0)

SYSTEM_PROMPT = """Answer ONLY from the context.
If the answer is not in the context, say: I don't know.
Keep it to one or two short sentences."""

# waste of time if you write the contxt create method
def build_context(chunks):
    context = ""
    number = 1
    for chunk in chunks:
        context = context + f"[{number}] {chunk['text']}\n\n"
        number = number + 1
    return context

def ask_rag(question):
    chunks = retrieve_good(question, k=10)
    if len(chunks) == 0:
        return "I don't know. I could not found this information in your document"

    context = build_context(chunks)

    messages = [
        {'role':'system', "content":SYSTEM_PROMPT},
        {'role':'user', 'content':f"Context:\n{context}\nQuestion: {question}"}
    ]

    reply = llm.invoke(messages)
    return reply.content

if __name__ == "__main__":
    while True:
        question = input("\nYou: ")
        if question == "exit":
            break
        print("Bot:", ask_rag(question))

    
