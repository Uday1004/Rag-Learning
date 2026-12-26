from langchain_core.chat_history import InMemoryChatMessageHistory
from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START,END
from langgraph.checkpoint.memory import InMemorySaver

from src.config import OLLAMA_URL, LLM_MODEL
from src.retrieval.retrieve import retrieve_good


memory = InMemorySaver()

llm = ChatOllama(
    model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0
)

class State(TypedDict):
    question:str
    chunks:list
    answer:str
    sources:list

def retrieve_node(state):
    chunks = retrieve_good(state['question'], k=5)
    return {"chunks":chunks}
#Code samjho: state se sawaal liya, chunks dhoondhe, aur sirf badli hui key chunks lautayi.


#create the context
def build_context(chunks):
    context = ''
    num = 1
    for chunk in chunks:
        context = context + f"[{num}] {chunk['text']}\n\n"
        num =num + 1
    return context

# source dhundho 
def build_sources(chunks):
    sources = []
    number = 1
    for chunk in chunks:
        meta = chunk["metadata"]
        sources.append({
            "number": number,
            "source": meta["source"],
            "page": meta.get("page"),
            "sheet": meta.get("sheet"),
        })
        number = number + 1
    return sources


SYSTEM_PROMPT = """Answer ONLY from the context.
If the answer is not in the context, say: I don't know.
Keep it to one or two short sentences."""

def generate_node(state):
    context = build_context(state['chunks'])
    reply = llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\nQuestion: {state['question']}"},
    ])
    return {"answer": reply.content, "sources": build_sources(state["chunks"])}

def no_answer_node(state):
    return {"answer": "I don't know. Ye jaankari documents mein nahi mili.", "sources": []}

def check_chunks(state):
    if len(state["chunks"]) > 0:
        return "generate"
    return "no_answer"

builder = StateGraph(State)

builder.add_node("retrieve", retrieve_node)
builder.add_node("generate", generate_node)
builder.add_node("no_answer", no_answer_node)

builder.add_edge(START, "retrieve")
builder.add_conditional_edges("retrieve", check_chunks, ["generate", "no_answer"])
builder.add_edge("generate", END)
builder.add_edge("no_answer", END)

graph = builder.compile(checkpointer=memory)

if __name__ == "__main__" :
    config = {"configurable": {"thread_id": "chat-1"}}


    while True:
        question = input("\nYou: ")
        if question == "exit":
            break

        result = graph.invoke({"question": question},config=config)
        print("Bot:", result["answer"])

        for source in result["sources"]:
            print("  ", source["number"], source["source"], source["page"], source["sheet"])


