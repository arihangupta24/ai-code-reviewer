import { useEffect, useRef, useState } from "react";
import { ArrowUp, Bot, LoaderCircle, MessageSquareText } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { api } from "../api";
import type { ChatTurn } from "../types";

export default function Assistant({ reviewId }: { reviewId: string }) {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const active = useRef(reviewId);
  useEffect(() => {
    active.current = reviewId;
    let cancelled = false;
    setTurns([]);
    setError("");
    setQuestion("");
    setLoading(true);
    setBusy(false);
    api
      .chatHistory(reviewId)
      .then((data) => {
        if (!cancelled) setTurns(data);
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
      active.current = "";
    };
  }, [reviewId]);
  async function send() {
    if (busy || !question.trim()) return;
    setBusy(true);
    setError("");
    try {
      const turn = await api.ask(reviewId, question.trim());
      if (active.current === reviewId) {
        setTurns((previous) => [...previous, turn]);
        setQuestion("");
      }
    } catch (e) {
      if (active.current === reviewId) setError((e as Error).message);
    } finally {
      if (active.current === reviewId) setBusy(false);
    }
  }
  return (
    <div className="assistant-panel">
      <div className="assistant-intro">
        <div className="mint-icon">
          <Bot size={20} />
        </div>
        <div>
          <h3>Understand the why.</h3>
          <p>Ask about this file, a finding, or a possible fix.</p>
        </div>
      </div>
      {loading ? (
        <p className="muted">Loading conversation…</p>
      ) : (
        turns.length === 0 && (
          <div className="assistant-prompts">
            {[
              "Explain the highest-priority issue.",
              "How would you test this code?",
              "Which changes should I make first?",
            ].map((text) => (
              <button key={text} onClick={() => setQuestion(text)}>
                <MessageSquareText size={14} />
                {text}
              </button>
            ))}
          </div>
        )
      )}
      <div className="chat-turns">
        {turns.map((turn, i) => (
          <article key={`${turn.created_at}-${i}`}>
            <div className="chat-question">{turn.question}</div>
            <div className="chat-answer markdown">
              <ReactMarkdown>{turn.answer}</ReactMarkdown>
            </div>
          </article>
        ))}
      </div>
      {error && (
        <div className="inline-error" role="alert">
          {error}
        </div>
      )}
      <form
        className="assistant-input"
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
      >
        <input
          aria-label="Ask the code assistant"
          placeholder="Ask about your code…"
          value={question}
          maxLength={2000}
          onChange={(e) => setQuestion(e.target.value)}
          disabled={busy || loading}
        />
        <button
          className="button primary"
          type="submit"
          aria-label="Send assistant question"
          disabled={!question.trim() || busy || loading}
        >
          {busy ? (
            <LoaderCircle className="spin" size={18} />
          ) : (
            <ArrowUp size={18} />
          )}
        </button>
      </form>
      <p className="footnote">
        Uses your configured AI provider. The latest 20 exchanges are shown;
        recent exchanges are included as context.
      </p>
    </div>
  );
}
