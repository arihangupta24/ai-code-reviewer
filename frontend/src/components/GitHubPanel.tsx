import { useState } from "react";
import {
  ArrowRight,
  FileCode2,
  GitBranch,
  Github,
  GitPullRequest,
  LoaderCircle,
  Search,
} from "lucide-react";
import { api } from "../api";
import type { PRResult, Review, Tree } from "../types";

interface Props {
  includeAI: boolean;
  onSelect: (review: Review) => void;
  onSaved: () => Promise<void>;
  onBusy: (busy: boolean) => void;
}
export default function GitHubPanel({
  includeAI,
  onSelect,
  onSaved,
  onBusy,
}: Props) {
  const [mode, setMode] = useState<"file" | "pr">("file");
  const [repository, setRepository] = useState("");
  const [ref, setRef] = useState("");
  const [number, setNumber] = useState("");
  const [tree, setTree] = useState<Tree | null>(null);
  const [batch, setBatch] = useState<PRResult | null>(null);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");
  async function run(action: () => Promise<void>, label: string) {
    setLoading(label);
    setError("");
    onBusy(true);
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading("");
      onBusy(false);
    }
  }
  return (
    <section className="github-panel panel">
      <div className="github-intro">
        <div className="github-icon">
          <Github size={28} />
        </div>
        <div>
          <h2>Bring your repository.</h2>
          <p>Review a file or inspect the changed files in a pull request.</p>
        </div>
        <span className="label-chip">READ-ONLY</span>
      </div>
      <div className="source-tabs">
        <button
          className={mode === "file" ? "selected" : ""}
          disabled={!!loading}
          onClick={() => setMode("file")}
        >
          <FileCode2 size={16} />
          Repository file
        </button>
        <button
          className={mode === "pr" ? "selected" : ""}
          disabled={!!loading}
          onClick={() => setMode("pr")}
        >
          <GitPullRequest size={16} />
          Pull request
        </button>
      </div>
      <form
        className="github-form"
        onSubmit={(e) => {
          e.preventDefault();
          void run(
            async () => {
              if (mode === "file") {
                setTree(await api.tree(repository, ref));
                setFilter("");
              } else {
                setBatch(
                  await api.reviewPR(repository, Number(number), includeAI),
                );
                await onSaved();
              }
            },
            mode === "file" ? "Loading repository" : "Reviewing changed files",
          );
        }}
      >
        <label className="field-label">
          Repository
          <input
            placeholder="owner/repository or GitHub URL"
            required
            value={repository}
            onChange={(e) => {
              setRepository(e.target.value);
              setTree(null);
              setBatch(null);
            }}
            disabled={!!loading}
          />
        </label>
        {mode === "file" ? (
          <label className="field-label secondary-input">
            Branch or commit <span>(optional)</span>
            <input
              placeholder="Default branch"
              value={ref}
              onChange={(e) => {
                setRef(e.target.value);
                setTree(null);
              }}
              disabled={!!loading}
            />
          </label>
        ) : (
          <label className="field-label secondary-input">
            Pull request number
            <input
              type="number"
              min={1}
              required
              placeholder="42"
              value={number}
              onChange={(e) => {
                setNumber(e.target.value);
                setBatch(null);
              }}
              disabled={!!loading}
            />
          </label>
        )}
        <button
          className="button primary"
          disabled={!repository.trim() || !!loading}
        >
          {loading ? (
            <LoaderCircle size={16} className="spin" />
          ) : (
            <Search size={16} />
          )}{" "}
          {mode === "file" ? "Browse files" : "Review PR"}
        </button>
      </form>
      <p className="footnote">
        Public repositories work without a token. For private repositories, set
        a read-only GITHUB_TOKEN on the backend. PR reviews inspect up to 3
        changed source files at a pinned commit; they do not post comments.
      </p>
      {loading && (
        <div className="loading-strip" role="status">
          <LoaderCircle size={16} className="spin" />
          {loading}…
        </div>
      )}
      {error && (
        <div className="inline-error" role="alert">
          {error}
        </div>
      )}
      {tree && mode === "file" && (
        <div className="repo-browser">
          <div className="repo-browser-heading">
            <span>
              <GitBranch size={15} />
              {tree.repository}
              <code>{tree.ref.slice(0, 7)}</code>
            </span>
            <input
              aria-label="Filter repository files"
              placeholder="Find a file…"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </div>
          {tree.limited && (
            <p className="notice">
              Showing the first 500 of {tree.total} eligible files.
            </p>
          )}
          <div className="repo-files">
            {tree.files
              .filter((f) =>
                f.path.toLowerCase().includes(filter.toLowerCase()),
              )
              .map((file) => (
                <button
                  key={file.path}
                  disabled={!!loading}
                  onClick={() =>
                    void run(async () => {
                      const review = await api.reviewFile(
                        tree.repository,
                        file.path,
                        tree.ref,
                        includeAI,
                      );
                      await onSaved();
                      onSelect(review);
                    }, `Reviewing ${file.path}`)
                  }
                >
                  <FileCode2 size={16} />
                  <span>{file.path}</span>
                  <small>{(file.size / 1000).toFixed(1)} KB</small>
                  <ArrowRight size={14} />
                </button>
              ))}
          </div>
          {!tree.files.length && (
            <p className="notice">
              No supported source files under 100 KB were found.
            </p>
          )}
        </div>
      )}
      {batch && mode === "pr" && (
        <div className="pr-results">
          <h3>{batch.title}</h3>
          <p className="footnote">{batch.scope}</p>
          <a href={batch.url} target="_blank" rel="noreferrer">
            View pull request ↗
          </a>
          {batch.reviews.map((review) => (
            <button
              className="pr-review"
              key={review.id}
              onClick={() => onSelect(review)}
            >
              <FileCode2 size={17} />
              <strong>{review.filename}</strong>
              <span>{review.findings.length} findings</span>
              <ArrowRight size={16} />
            </button>
          ))}
          {batch.skipped.length > 0 && (
            <details>
              <summary>{batch.skipped.length} files skipped</summary>
              {batch.skipped.map((file, i) => (
                <p className="footnote" key={i}>
                  {file.path}: {file.reason}
                </p>
              ))}
            </details>
          )}
          {batch.limited && (
            <p className="notice">
              Only the first 100 changed files were considered. This is a
              partial PR review.
            </p>
          )}
          {!batch.reviews.length && (
            <p className="notice">
              No eligible files were reviewed. Check the skipped-file details.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
