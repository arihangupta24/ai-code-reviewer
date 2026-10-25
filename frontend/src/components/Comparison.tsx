import { diffLines } from "diff";
import { ArrowDownToLine, ArrowRight, GitCompareArrows } from "lucide-react";
import { downloadText } from "../lib";
import type { Review } from "../types";

export default function Comparison({ review }: { review: Review }) {
  if (!review.improved_code)
    return (
      <div className="empty-state">
        <GitCompareArrows size={30} />
        <h3>No proposed rewrite</h3>
        <p>
          There are no safe automatic fixes or AI code suggestions for this
          review. Findings may still include changes to make manually.
        </p>
      </div>
    );
  const changes = diffLines(review.code, review.improved_code);
  const before: { text: string; changed: boolean }[] = [];
  const after: { text: string; changed: boolean }[] = [];
  for (const part of changes) {
    const lines = part.value.replace(/\n$/, "").split("\n");
    if (!part.added)
      before.push(...lines.map((text) => ({ text, changed: !!part.removed })));
    if (!part.removed)
      after.push(...lines.map((text) => ({ text, changed: !!part.added })));
  }
  return (
    <div className="comparison">
      <div className="comparison-note">
        <span className="label-chip">{review.improvement_source}</span>
        <p>{review.change_explanation}</p>
        <small>
          Suggested code has not been executed or functionally tested. Review
          before applying.
        </small>
      </div>
      <div className="diff-grid">
        {[
          { title: "Original", rows: before, kind: "before" },
          { title: "Suggested", rows: after, kind: "after" },
        ].map(({ title, rows, kind }) => (
          <div className="diff-pane" key={kind}>
            <div className="diff-header">
              <span>{title}</span>
              {kind === "after" ? (
                <button
                  className="icon-button"
                  aria-label="Download suggested code"
                  title="Download suggested code"
                  onClick={() =>
                    downloadText(
                      "suggested-" + review.filename.split("/").pop(),
                      review.improved_code!,
                    )
                  }
                >
                  <ArrowDownToLine size={15} />
                </button>
              ) : (
                <ArrowRight size={15} />
              )}
            </div>
            <pre>
              {rows.map((row, i) => (
                <div
                  className={row.changed ? `diff-line ${kind}` : "diff-line"}
                  key={i}
                >
                  <span className="diff-number">{i + 1}</span>
                  <code>{row.text || " "}</code>
                </div>
              ))}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
