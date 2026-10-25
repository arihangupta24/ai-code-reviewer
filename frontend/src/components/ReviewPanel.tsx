import { useState } from "react";
import {
  ArrowDownToLine,
  ArrowUpRight,
  Bug,
  Check,
  ChevronDown,
  CircleCheck,
  GitCompareArrows,
  ListFilter,
  MessageSquareText,
  ScanLine,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type { Review } from "../types";
import { downloadText, scoreTone } from "../lib";
import Comparison from "./Comparison";
import Assistant from "./Assistant";

interface Props {
  review: Review | null;
  busy: boolean;
  elapsed: number;
  onJump: (line: number) => void;
  stale: boolean;
}
export default function ReviewPanel({
  review,
  busy,
  elapsed,
  onJump,
  stale,
}: Props) {
  const [tab, setTab] = useState("findings");
  const [filter, setFilter] = useState("all");
  const shown =
    review?.findings.filter((f) => filter === "all" || f.category === filter) ??
    [];
  return (
    <section className="results-panel panel">
      <div className="panel-heading">
        <div className="heading-icon">
          <ScanLine size={17} />
          <h2>Review report</h2>
        </div>
        {review && (
          <button
            className="icon-button"
            aria-label="Export review JSON"
            title="Export review JSON"
            onClick={() =>
              downloadText(
                `review-${review.id.slice(0, 8)}.json`,
                JSON.stringify(review, null, 2),
                "application/json",
              )
            }
          >
            <ArrowDownToLine size={17} />
          </button>
        )}
      </div>
      {busy ? (
        <div className="review-loading" role="status">
          <div className="scan-orbit">
            <ScanLine size={34} />
          </div>
          <h3>A closer look at your code.</h3>
          <p>Running the configured analyzers and any requested AI review.</p>
          <div className="progress-track">
            <div />
          </div>
          <span>{elapsed}s elapsed · AI reviews may take a little longer</span>
        </div>
      ) : !review ? (
        <div className="review-empty">
          <div className="empty-illustration">
            <div className="code-card-mini">
              <span />
              <span />
              <span />
              <span />
            </div>
            <div className="floating-check">
              <Check size={22} />
            </div>
          </div>
          <span className="eyebrow">A FRESH PERSPECTIVE</span>
          <h3>
            Small details.
            <br />
            Better software.
          </h3>
          <p>
            Run a review to surface issues, understand their impact, and explore
            practical fixes.
          </p>
          <div className="empty-features">
            <span>
              <ShieldCheck size={15} />
              Security
            </span>
            <span>
              <Bug size={15} />
              Bugs
            </span>
            <span>
              <Sparkles size={15} />
              Code quality
            </span>
          </div>
        </div>
      ) : (
        <>
          {stale && (
            <div className="stale-note">
              The editor has changed. This report describes the previous
              version.
            </div>
          )}
          <div className="report-summary">
            <div
              className={`score-ring ${scoreTone(review.score)}`}
              style={
                {
                  "--score": `${(review.score ?? 0) * 3.6}deg`,
                } as React.CSSProperties
              }
            >
              <div>
                <strong>{review.score ?? "—"}</strong>
                <span>/ 100</span>
              </div>
            </div>
            <div>
              <span className="eyebrow">QUALITY SIGNAL</span>
              <p>{review.summary}</p>
              <span className="muted tiny">
                {review.findings.length} findings ·{" "}
                {(review.duration_ms / 1000).toFixed(1)}s ·{" "}
                {review.metrics.lines} lines reviewed
              </span>
            </div>
          </div>
          <details className="coverage">
            <summary>
              Analyzer coverage & scoring <ChevronDown size={14} />
            </summary>
            <div className="coverage-list">
              {review.checks.map((check) => (
                <div key={check.name}>
                  <span className={`status-dot ${check.status}`} />
                  <strong>{check.name}</strong>
                  <span>{check.status}</span>
                  <p>{check.detail}</p>
                </div>
              ))}
            </div>
            <p className="footnote">{review.score_explanation}</p>
          </details>
          <div className="report-tabs" role="tablist" aria-label="Review views">
            {[
              { key: "findings", label: "Findings", Icon: ListFilter },
              { key: "compare", label: "Compare", Icon: GitCompareArrows },
              { key: "assistant", label: "Ask AI", Icon: MessageSquareText },
            ].map(({ key, label, Icon }) => (
              <button
                key={key}
                role="tab"
                aria-selected={tab === key}
                onClick={() => setTab(key)}
              >
                <Icon size={15} />
                {label}
                {key === "findings" && <span>{review.findings.length}</span>}
              </button>
            ))}
          </div>
          {tab === "findings" ? (
            <div className="findings-body">
              <div className="finding-filters">
                {["all", "security", "bug", "performance", "quality"].map(
                  (value) => (
                    <button
                      key={value}
                      className={filter === value ? "selected" : ""}
                      onClick={() => setFilter(value)}
                    >
                      {value === "all"
                        ? "All issues"
                        : value === "bug"
                          ? "Bugs"
                          : value[0].toUpperCase() + value.slice(1)}
                    </button>
                  ),
                )}
              </div>
              {shown.length ? (
                <div className="finding-list">
                  {shown.map((finding) => (
                    <article
                      className={`finding-card ${finding.severity}`}
                      key={finding.id}
                    >
                      <div className="finding-top">
                        <span className={`severity ${finding.severity}`}>
                          {finding.severity}
                        </span>
                        <span className="rule-name">
                          {finding.tool} · {finding.rule}
                        </span>
                        <button
                          className="line-link"
                          onClick={() => onJump(finding.line)}
                          disabled={stale}
                          title={
                            stale
                              ? "Restore the reviewed source to jump to this line."
                              : "Jump to source line"
                          }
                        >
                          L{finding.line}
                          <ArrowUpRight size={13} />
                        </button>
                      </div>
                      <h3>{finding.title}</h3>
                      <p>{finding.explanation}</p>
                      <details className="suggestion-detail">
                        <summary>
                          Suggested approach <ChevronDown size={13} />
                        </summary>
                        <p>
                          {finding.suggestion ||
                            "Review this finding in the context of your application."}
                        </p>
                        <small>
                          Confidence: {finding.confidence}. Static and AI
                          findings can include false positives.
                        </small>
                      </details>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="empty-state compact">
                  <CircleCheck size={26} />
                  <h3>No {filter === "all" ? "" : filter + " "}findings</h3>
                  <p>
                    Results reflect completed checks only. Review the analyzer
                    coverage above.
                  </p>
                </div>
              )}
            </div>
          ) : tab === "compare" ? (
            <Comparison review={review} />
          ) : (
            <Assistant reviewId={review.id} />
          )}
        </>
      )}
    </section>
  );
}
