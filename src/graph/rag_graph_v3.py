# ============================================================
# RAG GRAPH V3: same graph as rag_graph.py (v1), but Gemini writes the answers
# ============================================================
# What changed from v1:
#   llm           : ChatGoogleGenerativeAI instead of ChatOllama
#   reply.text    : Gemini 3 returns reply.content as a list, .text is always a string
#   found         : LLM also says if the answer was found; if not, sources are hidden
#                   and the user is pointed to HR instead of a plain "I don't know"
# What did NOT change: search, embeddings (still Ollama), nodes, edges, memory
# The key is read from .env (GEMINI_API)
#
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
#   followup_qus_node : reads the diary BEFORE search, LLM writes the full question
#                   "aur uska stock?" -> "What is the stock of the Ergonomic Chair?"
#   Why needed    : in RAG, search runs before the answer, and search cannot read the chat
#
# START -> followup -> retrieve -> generate  -> END        (chunks found)
#                      retrieve -> rewrite   -> retrieve   (not found, try once more)
#                      retrieve -> no_answer -> END        (still not found)
#
# Run from the rag-project folder: python -m src.graph.rag_graph_v3
# ============================================================

import operator
import os
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START,END
from langgraph.checkpoint.memory import InMemorySaver

from src.retrieval.retrieve import retrieve_good

load_dotenv()

memory = InMemorySaver()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GEMINI_API"),
)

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
    print("  rewrite:", reply.text)
    return {"question": reply.text, "tries": 1}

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
    print("  follow-up:", reply.text)
    return {"question": reply.text}




# LLM must return both: was the answer found, and the answer text
class Answer(BaseModel):
    found: bool
    answer: str

answer_llm = llm.with_structured_output(Answer)

SYSTEM_PROMPT = """You are a friendly HR assistant. Answer ONLY from the context, in one or two short sentences.

found: true if the context answers the question, otherwise false.
answer: if found is false, politely say you could not find it in the documents. If the context has something closely related, mention it. Then suggest writing to hr@sunrise.example.
Never make up phone numbers, emails or rules."""

def generate_node(state):
    context = build_context(state["chunks"])
    result = answer_llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\nQuestion: {state['question']}"},
    ])

    # show sources only when the answer really came from them
    sources = []
    if result.found:
        sources = build_sources(state["chunks"])

    return {
        "answer": result.answer,
        "sources": sources,
        "history": ["User: " + state["question"], "Bot: " + result.answer],
    }

# no chunks at all -> fixed message, LLM is not called
def no_answer_node(state):
    return {"answer": "Sorry, I could not find this in the company documents. You can write to hr@sunrise.example for help.", "sources": []}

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


