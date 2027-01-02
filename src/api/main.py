import os
import logging
from typing import Literal

from fastapi import Depends,FastAPI, HTTPException
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from fastapi.responses import StreamingResponse

from src.graph.agent_graph import graph

logger = logging.getLogger("rag")
app = FastAPI()

APP_API_KEY = os.getenv("RAG_API_KEY", "")
if APP_API_KEY == "":
    raise RuntimeError("RAG_API_KEY is missing in .env")

key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def check_key(key=Depends(key_header)):
    if key != APP_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    thread_id: str = Field(min_length=1, max_length=100)
    model: Literal["gemini", "qwen"] = "gemini"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", dependencies=[Depends(check_key)] )
def ask(body: AskRequest):
    config = {"configurable": {"thread_id": body.thread_id, "model": body.model}, "recursion_limit": 10}
    start = {"messages": [{"role": "user", "content": body.question}]}
    try:
        result = graph.invoke(start, config)
    except Exception:
        logger.exception("ask failed")
        raise HTTPException(status_code=503, detail="The assistant is not available right now")
    return {"answer": result["messages"][-1].text}

def stream_answer(question, thread_id, model):
    config = {"configurable": {"thread_id": thread_id, "model": model}, "recursion_limit": 10}
    start = {"messages": [{"role": "user", "content": question}]}

    # status 200 is already sent, so an error can only be sent as text
    try:
        for chunk, info in graph.stream(start, config, stream_mode="messages"):
            if info["langgraph_node"] == "llm" and chunk.text != "":
                yield chunk.text
    except Exception:
        logger.exception("stream failed")
        yield "\n\n[Error] The assistant is not available right now. Please try again."


@app.post("/ask/stream", dependencies=[Depends(check_key)])
def ask_stream(body: AskRequest):
    return StreamingResponse(stream_answer(body.question, body.thread_id, body.model), media_type="text/plain")