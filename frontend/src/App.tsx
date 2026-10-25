import { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Braces,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  Clock3,
  Code2,
  Github,
  LoaderCircle,
  Play,
  Plus,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "./api";
import { languageFor, previousScore, SAMPLE, scoreTone } from "./lib";
import type { Health, History, Review } from "./types";
import CodeEditor from "./components/CodeEditor";
import ReviewPanel from "./components/ReviewPanel";
import GitHubPanel from "./components/GitHubPanel";
import HistoryPanel from "./components/HistoryPanel";

type View = "workspace" | "history" | "github";
export default function App() {
  const [view, setView] = useState<View>("workspace");
  const [code, setCode] = useState(SAMPLE);
  const [filename, setFilename] = useState("orders.py");
  const [includeAI, setIncludeAI] = useState(true);
  const [review, setReview] = useState<Review | null>(null);
  const [history, setHistory] = useState<History>({ reviews: [], total: 0 });
  const [health, setHealth] = useState<Health | null>(null);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [targetLine, setTargetLine] = useState<number | null>(null);
  const runtime = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    let cancelled = false;
    Promise.all([api.health(), api.history()])
      .then(([status, records]) => {
        if (cancelled) return;
        setHealth(status);
        setHistory(records);
        if (status.ai_provider === "disabled") setIncludeAI(false);
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, []);
  useEffect(() => {
    if (!busy) return;
    setElapsed(0);
    const start = Date.now();
    const timer = setInterval(
      () => setElapsed(Math.floor((Date.now() - start) / 1000)),
      1000,
    );
    return () => clearInterval(timer);
  }, [busy]);
  async function refreshHistory() {
    setHistory(await api.history());
  }
  function showReview(result: Review) {
    setReview(result);
    setFilename(result.filename);
    setCode(result.code);
    setTargetLine(null);
    setView("workspace");
    setError("");
  }
  async function runReview() {
    if (busy || !code.trim()) return;
    setBusy(true);
    setError("");
    setTargetLine(null);
    try {
      const result = await api.review(filename, code, includeAI);
      showReview(result);
      try {
        await refreshHistory();
      } catch {
        setError(
          "Review saved, but the history list could not refresh. Reopen the app to retry.",
        );
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function openReview(id: string) {
    setBusy(true);
    setError("");
    try {
      showReview(await api.getReview(id));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function loadMore() {
    setBusy(true);
    setError("");
    try {
      const page = await api.history(history.reviews.length);
      setHistory((previous) => ({
        total: page.total,
        reviews: [
          ...previous.reviews,
          ...page.reviews.filter(
            (r) => !previous.reviews.some((old) => old.id === r.id),
          ),
        ],
      }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function upload(file: File) {
    setError("");
    try {
      if (file.size > 100000)
        throw new Error("Choose a source file smaller than 100 KB.");
      if (!/\.(py|jsx?|tsx?)$/i.test(file.name))
        throw new Error(
          "Choose a Python, JavaScript or TypeScript source file.",
        );
      const text = new TextDecoder("utf-8", { fatal: true }).decode(
        await file.arrayBuffer(),
      );
      if (text.length > 60000 || !text.trim() || text.includes("\0"))
        throw new Error(
          "Use non-empty text source code with at most 60,000 characters.",
        );
      setCode(text);
      setFilename(file.name);
      setTargetLine(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  function newReview() {
    setView("workspace");
    setCode("");
    setFilename("review.py");
    setReview(null);
    setTargetLine(null);
    setError("");
  }
  function sample() {
    setCode(SAMPLE);
    setFilename("orders.py");
    setTargetLine(null);
    setError("");
  }
  const stale =
    !!review && (code !== review.code || filename !== review.filename);
  const previous = review ? previousScore(review, history.reviews) : null;
  const delta =
    review?.score != null && previous != null ? review.score - previous : null;
  const highCount =
    review?.findings.filter((f) => ["high", "critical"].includes(f.severity))
      .length ?? 0;
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            if (!busy) setView("workspace");
          }}
        >
          <span className="brand-mark">
            <Code2 size={24} />
          </span>
          <span>
            reviewlab<span className="brand-period">.</span>
          </span>
        </a>
        <div className="workspace-switch">
          <span className="workspace-avatar">AG</span>
          <div>
            <strong>Personal workspace</strong>
            <small>AI Code Reviewer</small>
          </div>
          <ChevronRight size={15} />
        </div>
        <button
          className="new-review button"
          onClick={newReview}
          disabled={busy}
        >
          <Plus size={17} />
          New review<span>↗</span>
        </button>
        <span className="sidebar-label">WORKSPACE</span>
        <nav className="main-nav" aria-label="Main navigation">
          {[
            {
              key: "workspace" as View,
              label: "Review workspace",
              Icon: Braces,
            },
            { key: "history" as View, label: "Review history", Icon: Clock3 },
            { key: "github" as View, label: "GitHub imports", Icon: Github },
          ].map(({ key, label, Icon }) => (
            <button
              key={key}
              className={view === key ? "active" : ""}
              onClick={() => {
                setView(key);
                setError("");
              }}
              disabled={busy}
            >
              <Icon size={18} />
              {label}
              {key === "history" && (
                <span className="nav-count">{history.total}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="sidebar-note">
          <div>
            <Sparkles size={18} />
            <strong>A little clarity goes far.</strong>
          </div>
          <p>
            Catch the details. Understand the tradeoffs. Ship with more
            confidence.
          </p>
          <span>BUILT FOR CURIOUS DEVELOPERS</span>
        </div>
        <div className="sidebar-bottom">
          <button onClick={() => runtime.current?.showModal()}>
            <CircleHelp size={17} />
            Runtime & setup
            <ArrowUpRight size={14} />
          </button>
          <div className="runtime-line">
            <span
              className={health ? "connection-dot online" : "connection-dot"}
            />
            {health ? "Backend connected" : "Backend not connected"}
            <span>v1.0</span>
          </div>
        </div>
      </aside>
      <main className="main-shell">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>Personal workspace</span>
            <ChevronRight size={13} />
            <strong>
              {view === "history"
                ? "Review history"
                : view === "github"
                  ? "GitHub imports"
                  : "Code review"}
            </strong>
          </div>
          <div className="topbar-right">
            <span className="local-badge">
              <span className="tiny-dot" />
              Local workspace
            </span>
            <span className="user-avatar">AG</span>
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">LESS GUESSWORK. BETTER CODE.</div>
              <h1>
                {view === "history"
                  ? "Every review, a little better."
                  : view === "github"
                    ? "Your code. A fresh perspective."
                    : "A second set of eyes."}
              </h1>
              <p>
                {view === "history"
                  ? "Revisit decisions, compare quality signals, and pick up where you left off."
                  : view === "github"
                    ? "Bring source files and pull requests into your review workspace."
                    : "Turn code into clear, actionable feedback with static analysis and AI."}
              </p>
            </div>
            {view === "workspace" && (
              <button
                className="button secondary"
                onClick={sample}
                disabled={busy}
              >
                <BookOpen size={16} />
                Try sample code
              </button>
            )}
          </div>
          {error && (
            <div className="error-banner" role="alert">
              <span>{error}</span>
              <button
                className="icon-button"
                onClick={() => setError("")}
                aria-label="Dismiss error"
              >
                <X size={17} />
              </button>
            </div>
          )}
          <div className="metrics-grid">
            <div className="metric-card">
              <span className="metric-icon mint">
                <Activity size={20} />
              </span>
              <div>
                <span className="metric-label">Latest quality signal</span>
                <strong className={scoreTone(review?.score ?? null)}>
                  {review?.score ?? "—"}
                  <small>
                    {review?.score != null ? "/ 100" : "Run your first review"}
                  </small>
                </strong>
              </div>
              {delta !== null && (
                <span className={`delta ${delta >= 0 ? "good" : "poor"}`}>
                  {delta > 0 ? "+" : ""}
                  {delta} pts
                </span>
              )}
            </div>
            <div className="metric-card">
              <span className="metric-icon peach">
                <ShieldCheck size={20} />
              </span>
              <div>
                <span className="metric-label">High-priority findings</span>
                <strong>
                  {review ? highCount : "—"}
                  <small>
                    {review ? "in this review" : "Awaiting analysis"}
                  </small>
                </strong>
              </div>
            </div>
            <div className="metric-card">
              <span className="metric-icon lilac">
                <CheckCircle2 size={20} />
              </span>
              <div>
                <span className="metric-label">Reviews saved</span>
                <strong>
                  {history.total}
                  <small>{health?.database ?? "Persistent history"}</small>
                </strong>
              </div>
            </div>
          </div>
          {view === "workspace" && (
            <>
              <div className="review-controls">
                <div className="section-title">
                  <span className="section-number">01</span>
                  <strong>Your review workspace</strong>
                </div>
                <div className="analysis-actions">
                  <label className="ai-toggle">
                    <input
                      type="checkbox"
                      checked={includeAI}
                      onChange={(e) => setIncludeAI(e.target.checked)}
                      disabled={busy}
                    />
                    <span className="toggle-track" />
                    <Sparkles size={15} />
                    Include AI insights
                  </label>
                  <button
                    className="button primary run-review"
                    onClick={() => void runReview()}
                    disabled={busy || !code.trim()}
                  >
                    {busy ? (
                      <LoaderCircle size={17} className="spin" />
                    ) : (
                      <Play size={15} fill="currentColor" />
                    )}
                    {busy ? `Reviewing · ${elapsed}s` : "Run review"}
                    {!busy && <ArrowRight size={16} />}
                  </button>
                </div>
              </div>
              <div className="workbench">
                <CodeEditor
                  code={code}
                  filename={filename}
                  disabled={busy}
                  targetLine={targetLine}
                  onCode={setCode}
                  onFilename={setFilename}
                  onUpload={(file) => void upload(file)}
                  onSample={sample}
                />
                <ReviewPanel
                  key={review?.id ?? "empty"}
                  review={review}
                  busy={busy}
                  elapsed={elapsed}
                  stale={stale}
                  onJump={(line) => {
                    setTargetLine(null);
                    requestAnimationFrame(() => setTargetLine(line));
                  }}
                />
              </div>
              <div className="workspace-footer">
                <span>
                  <ShieldCheck size={14} />
                  Submitted code is analyzed, never executed.
                </span>
                <span>
                  {includeAI
                    ? `AI sends code to your configured ${health?.ai_provider ?? "AI"} provider.`
                    : "AI off · static analysis only."}{" "}
                  {languageFor(filename) !== "Python" &&
                    "JS/TS static checks require Semgrep."}
                </span>
              </div>
            </>
          )}
          {view === "github" && (
            <>
              <div className="github-ai-control">
                <label className="ai-toggle">
                  <input
                    type="checkbox"
                    checked={includeAI}
                    onChange={(e) => setIncludeAI(e.target.checked)}
                    disabled={busy}
                  />
                  <span className="toggle-track" />
                  <Sparkles size={15} />
                  Include AI insights
                </label>
                <span className="footnote">
                  When enabled, imported code is sent to your configured AI
                  provider.
                </span>
              </div>
              <GitHubPanel
                includeAI={includeAI}
                onSelect={showReview}
                onSaved={refreshHistory}
                onBusy={setBusy}
              />
            </>
          )}
          {view === "history" && (
            <HistoryPanel
              reviews={history.reviews}
              total={history.total}
              busy={busy}
              onOpen={(id) => void openReview(id)}
              onMore={() => void loadMore()}
            />
          )}
          <footer className="page-footer">
            <span>
              REVIEWLAB <span className="footer-dot">/</span> THOUGHTFUL CODE,
              ONE REVIEW AT A TIME.
            </span>
            <span>Python · JavaScript · TypeScript</span>
          </footer>
        </div>
      </main>
      <dialog className="runtime-dialog" ref={runtime}>
        <div className="panel-heading">
          <h2>Runtime & setup</h2>
          <button
            className="icon-button"
            aria-label="Close runtime details"
            onClick={() => runtime.current?.close()}
          >
            <X size={18} />
          </button>
        </div>
        <div className="dialog-content">
          <p>
            Configure the backend in the project’s <code>.env</code> file.
            Restart it after configuration changes.
          </p>
          <dl>
            <dt>AI provider</dt>
            <dd>{health?.ai_provider ?? "Unavailable"}</dd>
            <dt>Model</dt>
            <dd>{health?.ai_model ?? "Unavailable"}</dd>
            <dt>Database</dt>
            <dd>{health?.database ?? "Unavailable"}</dd>
            <dt>GitHub token</dt>
            <dd>
              {health?.github_token_configured
                ? "Configured on backend"
                : "Public repositories only"}
            </dd>
          </dl>
          <div className="runtime-tools">
            {Object.entries(health?.tools ?? {}).map(([name, available]) => (
              <span key={name}>
                <span
                  className={`status-dot ${available ? "completed" : "unavailable"}`}
                />
                {name} · {available ? "installed" : "not installed"}
              </span>
            ))}
          </div>
          <p>
            For local AI, run <code>ollama pull qwen3:8b</code> and start
            Ollama. You can also configure an OpenAI-compatible API.
          </p>
          <p>
            Semgrep is included in the Linux Docker image. See the README for
            installation, the project structure, and implemented versus planned
            features.
          </p>
          <button
            className="button secondary"
            onClick={() => {
              api
                .health()
                .then(setHealth)
                .catch((e) => setError(e.message));
            }}
          >
            Refresh connection
          </button>
        </div>
      </dialog>
    </div>
  );
}
