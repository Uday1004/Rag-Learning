# ============================================================
# RAG GRAPH: question -> answer from our own documents
# ============================================================
# Day 1: basic RAG in a graph
#   retrieve  (R)   : find the chunks closest to the question
#   generate  (A+G) : put the chunks in the prompt, LLM writes the answer
#   no_answer       : no good chunks -> "I don't know", LLM is not called
#   sources         : file/page/sheet come from metadata, not from the LLM
#
# Day 2 (part 1): query rewriting (loop)
#   Problem   : Hinglish or unclear questions score below 0.6, so search fails
#   rewrite   : LLM rewrites the question in clear English, then search again
#   tries     : 0 -> 1 after a rewrite, so it happens only once
#
# Day 2 (part 2): follow-up questions
#   Problem       : "aur uska stock?" -> search does not know what "uska" means
#   InMemorySaver : the diary, it saves the chat (RAM only, lost on restart)
#   history       : the list of old questions and answers saved in the state
#   followup_node : reads the diary BEFORE search, LLM writes the full question
#                   "aur uska stock?" -> "What is the stock of the Ergonomic Chair?"
#   Why needed    : in RAG, search runs before the answer, and search cannot read the chat
#
# START -> followup -> retrieve -> generate  -> END        (chunks found)
#                      retrieve -> rewrite   -> retrieve   (not found, try once more)
#                      retrieve -> no_answer -> END        (still not found)
#
# Run from the rag-project folder: python -m src.graph.rag_graph
# ============================================================

from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START,END
from langgraph.checkpoint.memory import InMemorySaver

from src.config import OLLAMA_URL, LLM_MODEL
from src.retrieval.retrieve import retrieve_good

import operator
from typing import Annotated, TypedDict


memory = InMemorySaver()

llm = ChatOllama(
    model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0
)

MAX_TRIES = 1

class State(TypedDict):
    question:str
    tries:int
    chunks:list
    answer:str
    sources:list
    history: Annotated[list, operator.add]

def retrieve_node(state):
    chunks = retrieve_good(state['question'], k=5)
    return {"chunks":chunks}
#Code samjho: state se sawaal liya, chunks dhoondhe, aur sirf badli hui key chunks lautayi.


#refine the question by llm itself called, query rewriting
def rewrite_node(state):
    reply = llm.invoke([
        {"role": "system", "content": "Rewrite the user's question as one clear English search question for a company handbook. Return only the question."},
        {"role": "user", "content": state["question"]},
    ])
    print("  rewrite:", reply.content)
    return {"question": reply.content, "tries": 1}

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

def followup_qus_node(state):
    history = state.get("history", [])
    if len(history) == 0:
        return {"question":state["question"]}
    
    old_chat = ""
    for line in history[-4:]:
        old_chat = old_chat + line + "\n"
    
    reply = llm.invoke([
        {"role": "system", "content": "Use the old chat to rewrite the new question as one complete English question. If it is about something else, keep its meaning. Return only the question."},
        {"role": "user", "content": f"Old chat:\n{old_chat}\nNew question: {state['question']}"},
    ])
    print("  follow-up:", reply.content)
    return {"question": reply.content}




SYSTEM_PROMPT = """Answer ONLY from the context.
If the answer is not in the context, say: I don't know.
Keep it to one or two short sentences."""

def generate_node(state):
    context = build_context(state['chunks'])
    reply = llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\nQuestion: {state['question']}"},
    ])
    return {"answer": reply.content, "sources": build_sources(state["chunks"]),"history": ["User: " + state["question"], "Bot: " + reply.content]}

def no_answer_node(state):
    return {"answer": "I don't know. Ye jaankari documents mein nahi mili.", "sources": []}

def check_chunks(state):
    if len(state["chunks"]) > 0:
        return "generate"
    if state['tries']==0:
        return 'rewrite'
    return "no_answer"

builder = StateGraph(State)

builder.add_node("retrieve", retrieve_node)
builder.add_node("generate", generate_node)
builder.add_node("no_answer", no_answer_node)
builder.add_node("rewrite", rewrite_node)
builder.add_node("followup_qus", followup_qus_node)


builder.add_edge(START, "followup_qus")
builder.add_edge("followup_qus", "retrieve")
builder.add_conditional_edges("retrieve", check_chunks, ["generate","rewrite", "no_answer"])
builder.add_edge("rewrite", "retrieve")
builder.add_edge("generate", END)
builder.add_edge("no_answer", END)

graph = builder.compile(checkpointer=memory)

if __name__ == "__main__" :
    config = {"configurable": {"thread_id": "chat-1"}}


    while True:
        question = input("\nYou: ")
        if question == "exit":
            break

        result = graph.invoke({"question": question, 'tries':0},config=config)
        print("Bot:", result["answer"])

        for source in result["sources"]:
            print("  ", source["number"], source["source"], source["page"], source["sheet"])


