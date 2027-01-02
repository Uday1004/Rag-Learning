import logging
import os

import requests

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

from src.config import LLM_MODEL, OLLAMA_URL
from src.retrieval.retrieve import retrieve_good

import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv()

# logs go to app.log, not to the chat screen
logging.basicConfig(filename="app.log", format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("rag")
logger.setLevel(logging.INFO)

@tool
def search_doc(query: str) -> str:
    """Search the company documents: HR handbook (leave, salary, notice period, work from home, travel, security) and product price list (price, stock, supplier).
    query is a short, clear English search question."""
    # try 3 times, because the network can fail for a moment
    chunks = None
    for attempt in range(1, 4):
        try:
            chunks = retrieve_good(query, k=5)
            logger.info("query=%s chunks=%d", query, len(chunks))
            break
        except requests.ConnectionError:
            logger.warning("search failed, attempt %d of 3, query=%s", attempt, query)

    # return text instead of crashing, so the LLM can tell the user politely
    if chunks is None:
        return "Search is not working right now. Tell the user to try again in a few minutes."

    if len(chunks) == 0:
        return "Nothing found in the documents."
    
    text = ""
    for chunk in chunks:
        meta = chunk['metadata']
        text = text + f"Source: {meta['source']}, page: {meta.get('page')}\n{chunk['text']}\n\n"
    
    return text

tools = [search_doc]

gemini = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GEMINI_API"),
)
# num_ctx: how much text the model can read at once (prompt + 5 chunks + chat)
qwen = ChatOllama(model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0, num_ctx=8192)

gemini_with_tools = gemini.bind_tools(tools)
qwen_with_tools = qwen.bind_tools(tools)

SYSTEM_PROMPT = """You are a friendly company assistant.
For any question about the company, its rules or its products, use search_doc first. Never answer these from your own knowledge.
For greetings, reply directly without a tool.

Answer length:
- For a simple question, answer in one or two short sentences.
- If the user asks to explain, for details or for the full policy, give a complete answer with the real numbers and rules, one short paragraph per topic. Do not just tell the user to read the handbook.

For a broad question that covers many topics, call search_doc once for each topic (for example leave, salary, notice period, work from home, travel, security), all in the same turn.

Choose the format that fits the answer, in markdown:
- One fact: a plain sentence, no formatting.
- Steps in order: a numbered list.
- Several separate points: a bullet list.
- Comparing items, or many items with the same fields (price, stock, grade): a table.
- Long answer with many topics: a short heading for each topic.
Mention the source file at the end.
If the documents do not have the answer, say so politely and suggest hr@sunrise.example."""

def llm_node(state, config: RunnableConfig):
    # the caller chooses the model, gemini is the default
    llm_with_tools = gemini_with_tools
    if config["configurable"].get("model") == "qwen":
        llm_with_tools = qwen_with_tools

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + state["messages"]
    reply = llm_with_tools.invoke(messages)
    return {"messages": [reply]}

builder = StateGraph(MessagesState)

builder.add_node("llm", llm_node)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", tools_condition)
builder.add_edge("tools", "llm")

conn = sqlite3.connect("data/memory.sqlite", check_same_thread=False)
graph = builder.compile(checkpointer=SqliteSaver(conn))


if __name__ == "__main__":
    # print(search_doc.invoke({"query": "When is salary paid?"}))
    config = {"configurable": {"thread_id": "chat-1"}, "recursion_limit":10}

    while True:
        qus = input("\nYou: ")
        if qus == "exit":
            break
        
        start = {"messages": [{"role": "user", "content": qus}]}
        print("Bot: ", end="")
        for chunk,info in graph.stream(start,config, stream_mode="messages"):
            if info["langgraph_node"] == "llm":
                print(chunk.text, end="", flush=True)
        print()

            

