// Both routes need the same request, only the path is different.
async function post(path, question, threadId, model) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: question, thread_id: threadId, model: model }),
  });

  if (response.status === 401) {
    throw new Error("API key is wrong. Check RAG_API_KEY in .env, then restart both servers.");
  }
  if (response.status === 503) {
    throw new Error("The assistant is not available right now. Check app.log.");
  }
  if (!response.ok) {
    throw new Error("Could not reach the assistant. Is the FastAPI server running on port 8000?");
  }
  return response;
}

// Normal: waits for the full answer, then calls onText one time.
export async function askNormal(question, threadId, model, onText) {
  const response = await post("/api/ask", question, threadId, model);
  const data = await response.json();
  onText(data.answer);
}

// Streaming: calls onText every time a new piece of the answer arrives.
export async function askStream(question, threadId, model, onText) {
  const response = await post("/api/ask/stream", question, threadId, model);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    onText(decoder.decode(value, { stream: true }));
  }
}
