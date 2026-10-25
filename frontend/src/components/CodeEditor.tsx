import { useEffect, useRef } from "react";
import { Braces, Upload, RotateCcw } from "lucide-react";
import { languageFor } from "../lib";

interface Props {
  code: string;
  filename: string;
  disabled: boolean;
  targetLine: number | null;
  onCode: (value: string) => void;
  onFilename: (value: string) => void;
  onUpload: (file: File) => void;
  onSample: () => void;
}
export default function CodeEditor({
  code,
  filename,
  disabled,
  targetLine,
  onCode,
  onFilename,
  onUpload,
  onSample,
}: Props) {
  const editor = useRef<HTMLTextAreaElement>(null);
  const gutter = useRef<HTMLDivElement>(null);
  const file = useRef<HTMLInputElement>(null);
  const lines = code.split("\n");
  useEffect(() => {
    if (targetLine === null || !editor.current) return;
    const currentLines = editor.current.value.split("\n");
    const start =
      currentLines.slice(0, targetLine - 1).join("\n").length +
      (targetLine > 1 ? 1 : 0);
    editor.current.focus();
    editor.current.setSelectionRange(
      start,
      start + (currentLines[targetLine - 1]?.length ?? 0),
    );
    editor.current.scrollTop = Math.max(0, (targetLine - 4) * 23);
  }, [targetLine]);
  return (
    <section className="editor-panel panel">
      <div className="panel-heading">
        <div className="heading-icon">
          <Braces size={17} />
          <h2>Source code</h2>
        </div>
        <span className="label-chip">EDITABLE</span>
      </div>
      <div className="editor-toolbar">
        <div className="file-field">
          <span className="file-dot" />
          <input
            aria-label="Source filename"
            value={filename}
            onChange={(e) => onFilename(e.target.value)}
            disabled={disabled}
            maxLength={200}
          />
        </div>
        <button
          className="icon-button"
          title="Load sample code"
          aria-label="Load sample code"
          onClick={onSample}
          disabled={disabled}
        >
          <RotateCcw size={16} />
        </button>
        <button
          className="button subtle small"
          onClick={() => file.current?.click()}
          disabled={disabled}
        >
          <Upload size={14} /> Upload file
        </button>
        <input
          ref={file}
          type="file"
          accept=".py,.js,.jsx,.ts,.tsx"
          className="sr-only"
          aria-label="Upload source file"
          onChange={(e) => {
            const selected = e.target.files?.[0];
            if (selected) onUpload(selected);
            e.target.value = "";
          }}
        />
      </div>
      <div className="code-editor">
        <div className="line-gutter" ref={gutter} aria-hidden="true">
          {lines.map((_, i) => (
            <div
              className={targetLine === i + 1 ? "highlight-line" : ""}
              key={i}
            >
              {i + 1}
            </div>
          ))}
        </div>
        <textarea
          ref={editor}
          aria-label="Source code editor"
          spellCheck={false}
          value={code}
          disabled={disabled}
          onChange={(e) => onCode(e.target.value)}
          maxLength={60000}
          onScroll={(e) => {
            if (gutter.current)
              gutter.current.scrollTop = e.currentTarget.scrollTop;
          }}
          onKeyDown={(e) => {
            if (e.key === "Tab" && !e.shiftKey) {
              e.preventDefault();
              const start = e.currentTarget.selectionStart;
              const end = e.currentTarget.selectionEnd;
              onCode(code.slice(0, start) + "    " + code.slice(end));
              requestAnimationFrame(() =>
                editor.current?.setSelectionRange(start + 4, start + 4),
              );
            }
          }}
        />
      </div>
      <div className="editor-status">
        <span>
          <span className="tiny-dot" />
          {languageFor(filename)}
        </span>
        <span>
          {lines.length} lines<span className="separator">·</span>
          {code.length.toLocaleString()} / 60,000 chars
        </span>
        <span>UTF-8</span>
      </div>
    </section>
  );
}
