import { useEffect, useRef, useState } from "react";
import { askNormal, askStream } from "./api.js";
import Answer from "./Answer.jsx";

const EXAMPLES = [
  "When is salary paid?",
  "What is the notice period?",
  "Can I work from home?",
  "Is there any sports related product?",
];

export default function App() {
  const [messages, setMessages] = useState([]); // [{ role: "user" | "bot", text, error }]
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState("stream"); // "stream" = /ask/stream, "normal" = /ask
  const [model, setModel] = useState("gemini"); // "gemini" or "qwen"
  const [threadId, setThreadId] = useState(() => crypto.randomUUID()); // one id = one chat in memory.sqlite
  const bottom = useRef(null);

  // always show the newest text
  useEffect(() => {
    bottom.current.scrollIntoView();
  }, [messages]);

  // change only the last message (the answer that is being written)
  function updateLast(change) {
    setMessages((old) => {
      const last = old[old.length - 1];
      return [...old.slice(0, -1), { ...last, ...change(last) }];
    });
  }

  async function send(text) {
    const clean = text.trim();
    if (clean === "" || loading) return;

    setQuestion("");
    setLoading(true);
    setMessages((old) => [
      ...old,
      { role: "user", text: clean },
      { role: "bot", text: "" },
    ]);

    let ask = askStream;
    if (mode === "normal") {
      ask = askNormal;
    }

    const startTime = Date.now();
    let firstTextTime = 0;
    let gotText = false;
    try {
      // each model gets its own memory, so one does not copy the other's answer
      await ask(clean, threadId + "-" + model, model, (piece) => {
        if (!gotText) firstTextTime = Date.now();
        gotText = true;
        updateLast((last) => ({ text: last.text + piece }));
      });
      if (gotText) {
        const first = ((firstTextTime - startTime) / 1000).toFixed(1);
        const total = ((Date.now() - startTime) / 1000).toFixed(1);
        const label = mode === "normal" ? "Normal" : "Streaming";
        updateLast(() => ({
          info: `${model === "qwen" ? "Qwen 3b" : "Gemini"}, ${label}: first text ${first}s, full answer ${total}s`,
        }));
      } else {
        updateLast(() => ({ error: "No answer came back. Check app.log." }));
      }
    } catch (err) {
      let message = err.message;
      if (err instanceof TypeError) {
        message =
          "The connection broke before the answer finished. Check app.log and the server terminal.";
      }
      updateLast(() => ({ error: message }));
    }
    setLoading(false);
  }

  function newChat() {
    setMessages([]);
    setThreadId(crypto.randomUUID());
  }

  function onKeyDown(e) {
    // Enter sends, Shift+Enter makes a new line
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send(question);
    }
  }

  return (
    <div className="app">
      <header>
        <h1>Company assistant</h1>
        <select
          id="model"
          aria-label="Model"
          value={model}
          onChange={(e) => setModel(e.target.value)}
          disabled={loading}
        >
          <option value="gemini">Gemini</option>
          <option value="qwen">Qwen 3b</option>
        </select>
        <select
          id="mode"
          aria-label="Answer mode"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
          disabled={loading}
        >
          <option value="stream">Streaming</option>
          <option value="normal">Normal</option>
        </select>
        <button
          className="plain"
          onClick={newChat}
          disabled={loading || messages.length === 0}
        >
          New chat
        </button>
      </header>

      <main>
        {messages.length === 0 && (
          <section className="empty">
            <h2>What do you want to know?</h2>
            <p>
              Ask about HR rules or products. Answers come from the company
              documents.
            </p>
            <div className="examples">
              {EXAMPLES.map((text) => (
                <button key={text} onClick={() => send(text)}>
                  {text}
                </button>
              ))}
            </div>
          </section>
        )}

        {messages.map((m, i) => (
          <div key={i} className={"message " + m.role}>
            {m.role === "user" && m.text}
            {m.role === "bot" && m.text !== "" && (
              <Answer text={m.text} done={Boolean(m.info || m.error)} />
            )}
            {m.role === "bot" && m.text === "" && !m.error && (
              <span className="wait">Searching the documents…</span>
            )}
            {m.info && <p className="info">{m.info}</p>}
            {m.error && (
              <p className="error" role="alert">
                {m.error}
              </p>
            )}
          </div>
        ))}
        <div ref={bottom} />
      </main>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(question);
        }}
      >
        <textarea
          aria-label="Your question"
          placeholder="Type your question"
          rows={1}
          maxLength={1000}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={onKeyDown}
          autoFocus
        />
        <button type="submit" disabled={loading || question.trim() === ""}>
          Send
        </button>
      </form>
    </div>
  );
}
