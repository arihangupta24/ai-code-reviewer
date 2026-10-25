import { useMemo, useState } from "react";
import {
  ArrowRight,
  Clock3,
  FileCode2,
  Search,
  TrendingUp,
} from "lucide-react";
import type { ReviewSummary } from "../types";
import { formatDate, scoreTone } from "../lib";

const groupKey = (r: ReviewSummary) =>
  `${r.filename} · ${r.origin.split("@")[0]}`;
export default function HistoryPanel({
  reviews,
  total,
  busy,
  onOpen,
  onMore,
}: {
  reviews: ReviewSummary[];
  total: number;
  busy: boolean;
  onOpen: (id: string) => void;
  onMore: () => void;
}) {
  const [search, setSearch] = useState("");
  const [file, setFile] = useState("");
  const files = useMemo(() => [...new Set(reviews.map(groupKey))], [reviews]);
  const filtered = reviews.filter(
    (r) =>
      (!file || groupKey(r) === file) &&
      r.filename.toLowerCase().includes(search.toLowerCase()),
  );
  const trend = file
    ? filtered
        .filter((r) => r.score !== null)
        .slice(0, 12)
        .reverse()
    : [];
  const points = trend
    .map(
      (r, i) =>
        `${20 + (i * 500) / Math.max(1, trend.length - 1)},${115 - (r.score ?? 0)}`,
    )
    .join(" ");
  return (
    <section className="history-panel panel">
      <div className="panel-heading">
        <div className="heading-icon">
          <Clock3 size={18} />
          <h2>Review history</h2>
        </div>
        <span className="label-chip">{total} SAVED</span>
      </div>
      <div className="history-controls">
        <label className="search-field">
          <Search size={16} />
          <input
            aria-label="Search saved reviews"
            placeholder="Search by filename…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </label>
        <select
          aria-label="Track a file over time"
          value={file}
          onChange={(e) => setFile(e.target.value)}
        >
          <option value="">All files</option>
          {files.map((value) => (
            <option value={value} key={value}>
              {value}
            </option>
          ))}
        </select>
      </div>
      {trend.length > 1 && (
        <div className="trend-panel">
          <div>
            <TrendingUp size={17} />
            <strong>Quality signal over time</strong>
            <span>{trend.length} saved reviews of this file</span>
          </div>
          <svg
            viewBox="0 0 540 140"
            role="img"
            aria-label={`Quality scores: ${trend.map((r) => r.score).join(", ")}`}
          >
            <line x1="20" x2="520" y1="115" y2="115" stroke="#dce4de" />
            <polyline
              points={points}
              fill="none"
              stroke="#25846a"
              strokeWidth="3"
              strokeLinejoin="round"
            />
            {trend.map((r, i) => (
              <g key={r.id}>
                <circle
                  cx={20 + (i * 500) / (trend.length - 1)}
                  cy={115 - (r.score ?? 0)}
                  r="4"
                  fill="#25846a"
                />
                <text
                  x={20 + (i * 500) / (trend.length - 1)}
                  y={103 - (r.score ?? 0)}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#426153"
                >
                  {r.score}
                </text>
              </g>
            ))}
          </svg>
          <p className="footnote">
            Heuristic scores depend on enabled analyzers and model output.
            Compare coverage as well as the score.
          </p>
        </div>
      )}
      {filtered.length ? (
        <div className="history-table">
          <div className="history-table-head">
            <span>FILE / REVIEW</span>
            <span>ISSUES</span>
            <span>SCORE</span>
            <span>REVIEWED</span>
            <span />
          </div>
          {filtered.map((review) => (
            <button
              className="history-row"
              key={review.id}
              onClick={() => onOpen(review.id)}
              disabled={busy}
            >
              <span className="history-file">
                <FileCode2 size={20} />
                <span>
                  <strong>{review.filename}</strong>
                  <small>
                    {review.language} ·{" "}
                    {review.origin.startsWith("pr:")
                      ? "Pull request"
                      : review.origin.startsWith("github:")
                        ? "GitHub"
                        : "Local source"}
                  </small>
                </span>
              </span>
              <span>
                {review.finding_count}
                <small>
                  {review.high_count
                    ? `${review.high_count} high priority`
                    : "No high-priority findings"}
                </small>
              </span>
              <span className={`score-pill ${scoreTone(review.score)}`}>
                {review.score ?? "—"}
              </span>
              <span className="date-cell">{formatDate(review.created_at)}</span>
              <ArrowRight size={16} />
            </button>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <Clock3 size={30} />
          <h3>
            {total ? "No matching reviews" : "Your progress starts here."}
          </h3>
          <p>
            {total
              ? "Try another filename or filter."
              : "Completed reviews are saved automatically, with findings, code and AI conversations."}
          </p>
        </div>
      )}
      {reviews.length < total && (
        <div className="load-more">
          <button className="button secondary" onClick={onMore} disabled={busy}>
            Load more reviews ({reviews.length} / {total})
          </button>
        </div>
      )}
    </section>
  );
}
