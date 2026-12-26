# ============================================================
# RAG GRAPH V2: same small model, better input for it
# ============================================================
# What changed from rag_graph.py (v1):
#   1. rewrite runs first   : Hinglish -> English, with examples in the prompt
#   2. search runs twice    : original question + English question, results merged
#   3. noise is filtered    : duplicate report.docx and sales orders are skipped
#   4. tables become lines  : "Grade: G1 - Trainee, Notice period: 15 days"
#   5. quote before answer  : LLM must copy the matching line first, then answer
#
# START -> rewrite -> retrieve -> generate  -> END   (chunks found)
#                     retrieve -> no_answer -> END   (nothing found)
#
# Run from the rag-project folder: python -m src.graph.rag_graph_v2
# ============================================================

from typing import TypedDict

from pydantic import BaseModel
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END

from src.config import OLLAMA_URL, LLM_MODEL
from src.retrieval.retrieve import retrieve_good

NO_ANSWER = "I don't know. I could not find this in the documents."
TOP_K = 4

llm = ChatOllama(model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0)


class State(TypedDict):
    question: str            # what the user typed, never changed
    english_question: str    # written by the LLM, used for search
    chunks: list
    quote: str
    answer: str
    sources: list


# ---------- 1. Rewrite ----------
class Rewrite(BaseModel):
    english_question: str


rewrite_llm = llm.with_structured_output(Rewrite)

REWRITE_PROMPT = """You prepare a question for a document search. The user may write in English or Hinglish (Hindi in English letters).
Translate the question to simple, correct English. Keep the meaning, names and numbers. If it is already English, copy it.

Hinglish words: chutti = leave, paisa or tankhwah = salary, ghar se kaam = work from home, naukri chhodna = resign, kab = when, kitna = how much, chori = stolen.

Examples:
"mujhe kitne sick leave milte hai" -> "How many sick leave days do I get?"
"FUR-009 ka stock kitna hai" -> "What is the stock of FUR-009?"
"Who won the cricket match?" -> "Who won the cricket match?\""""


def rewrite_node(state):
    result = rewrite_llm.invoke([
        {"role": "system", "content": REWRITE_PROMPT},
        {"role": "user", "content": state["question"]},
    ])
    print("  rewrite:", result.english_question)
    return {"english_question": result.english_question}


# ---------- 2. Retrieve ----------
def make_filter(question):
    # report.docx is the same handbook as report.pdf, so skip the duplicate
    skip_docx = {"source": {"$ne": "report.docx"}}
    text = question.lower()
    if "order" in text or "sales" in text or "ord-" in text:
        return skip_docx
    # sales rows match almost any question, so use them only when asked
    skip_sales = {"sheet": {"$ne": "Sales_Q3_2026"}}
    return {"$and": [skip_docx, skip_sales]}


def get_score(chunk):
    return chunk["score"]


def retrieve_node(state):
    where = make_filter(state["question"])
    questions = [state["question"]]
    if state["english_question"] != state["question"]:
        questions.append(state["english_question"])

    # search with every question, keep the best score of each chunk
    best = {}
    for question in questions:
        for chunk in retrieve_good(question, k=TOP_K, where=where):
            text = chunk["text"]
            if text not in best or chunk["score"] > best[text]["score"]:
                best[text] = chunk

    chunks = sorted(best.values(), key=get_score, reverse=True)
    chunks = chunks[:TOP_K]
    print("  chunks:", len(chunks))
    return {"chunks": chunks}


def check_chunks(state):
    if len(state["chunks"]) > 0:
        return "generate"
    return "no_answer"


# ---------- 3. Generate ----------
def split_row(line):
    cells = []
    for cell in line.strip().strip("|").split("|"):
        cells.append(cell.replace("<br>", " ").strip())
    return cells


def is_separator(line):
    # a line like |---|---|
    rest = line.replace("|", "").replace("-", "").replace(":", "").strip()
    return line.strip().startswith("|") and "-" in line and rest == ""


def tables_to_lines(text):
    # small models pick the wrong table row, so repeat the column name in every row
    lines = text.split("\n")
    output = []
    header = []
    for i in range(len(lines)):
        line = lines[i]
        if not line.strip().startswith("|"):
            header = []
            output.append(line)
            continue
        if is_separator(line):
            continue
        if i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = split_row(line)
            continue
        cells = split_row(line)
        if len(header) != len(cells):
            output.append(line)
            continue
        parts = []
        for j in range(len(cells)):
            parts.append(f"{header[j]}: {cells[j]}")
        output.append("- " + ", ".join(parts))
    return "\n".join(output)


def build_context(chunks):
    context = ""
    number = 1
    for chunk in chunks:
        context = context + f"[{number}] {tables_to_lines(chunk['text'])}\n\n"
        number = number + 1
    return context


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


class Answer(BaseModel):
    quote: str
    answer: str


answer_llm = llm.with_structured_output(Answer)

ANSWER_PROMPT = """You answer questions about a company using ONLY the context.

quote: copy the one sentence or row from the context that answers the question. If nothing in the context answers it, write NONE.
answer: answer the question in one or two short sentences, using only the quote. Start with Yes or No if it is a yes/no question. Compare numbers carefully. If the quote is NONE, write: I don't know."""


def generate_node(state):
    context = build_context(state["chunks"])
    result = answer_llm.invoke([
        {"role": "system", "content": ANSWER_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\nQuestion: {state['question']}\nQuestion in English: {state['english_question']}"},
    ])
    if result.quote.strip().upper() == "NONE":
        return {"quote": "", "answer": NO_ANSWER, "sources": []}
    return {"quote": result.quote, "answer": result.answer, "sources": build_sources(state["chunks"])}


def no_answer_node(state):
    return {"quote": "", "answer": NO_ANSWER, "sources": []}


# ---------- 4. Graph ----------
builder = StateGraph(State)
builder.add_node("rewrite", rewrite_node)
builder.add_node("retrieve", retrieve_node)
builder.add_node("generate", generate_node)
builder.add_node("no_answer", no_answer_node)

builder.add_edge(START, "rewrite")
builder.add_edge("rewrite", "retrieve")
builder.add_conditional_edges("retrieve", check_chunks, ["generate", "no_answer"])
builder.add_edge("generate", END)
builder.add_edge("no_answer", END)
graph = builder.compile()


if __name__ == "__main__":
    while True:
        question = input("\nYou: ")
        if question == "exit":
            break

        result = graph.invoke({"question": question})
        print("Bot:", result["answer"])
        if result["quote"] != "":
            print("  quote:", result["quote"])
        for source in result["sources"]:
            place = ""
            if source["page"] is not None:
                place = f"page {source['page']}"
            if source["sheet"] is not None:
                place = f"sheet {source['sheet']}"
            print(f"   [{source['number']}] {source['source']} {place}")
