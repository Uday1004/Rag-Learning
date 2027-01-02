import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function Answer({ text, done }) {
  const [label, setLabel] = useState("Copy");
  const [shown, setShown] = useState(0); // how many letters are on the screen
  const box = useRef(null);

  // the model sends big pieces, so show them a few letters at a time
  useEffect(() => {
    if (shown >= text.length) return;

    const timer = setTimeout(() => {
      const left = text.length - shown;
      setShown(shown + Math.max(2, Math.ceil(left / 25)));
      box.current.scrollIntoView({ block: "end" });
    }, 20);

    return () => clearTimeout(timer);
  }, [shown, text]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setLabel("Copied");
    } catch {
      setLabel("Copy failed");
    }
    setTimeout(() => setLabel("Copy"), 2000);
  }

  return (
    <section className="answer" ref={box}>
      <div className="answer-top">
        <span>Answer</span>
        <button onClick={copy} disabled={!done}>
          {label}
        </button>
      </div>
      <div className="md">
        <Markdown remarkPlugins={[remarkGfm]}>{text.slice(0, shown)}</Markdown>
      </div>
    </section>
  );
}
