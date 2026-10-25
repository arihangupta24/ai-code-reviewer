import assert from "node:assert/strict";
import test from "node:test";
import { languageFor, previousScore, scoreTone } from "../frontend/src/lib.ts";
import type { Review, ReviewSummary } from "../frontend/src/types.ts";

test("language detection covers supported extensions", () => {
  assert.equal(languageFor("folder/source.PY"), "Python");
  assert.equal(languageFor("app.tsx"), "TypeScript");
  assert.equal(languageFor("app.jsx"), "JavaScript");
});
test("missing score stays distinct from a zero score", () => {
  assert.equal(scoreTone(null), "neutral");
  assert.equal(scoreTone(0), "poor");
  assert.equal(scoreTone(90), "good");
});
test("score comparison uses an older review of the same file and origin", () => {
  const review = {
    id: "now",
    filename: "app.py",
    origin: "github:one/repo@new",
    created_at: "2026-10-25T12:00:00Z",
  } as Review;
  const history = [
    {
      id: "other-repo",
      filename: "app.py",
      origin: "github:two/repo@old",
      created_at: "2026-10-24T12:00:00Z",
      score: 99,
    },
    {
      id: "same",
      filename: "app.py",
      origin: "github:one/repo@old",
      created_at: "2026-10-24T12:00:00Z",
      score: 65,
    },
  ] as ReviewSummary[];
  assert.equal(previousScore(review, history), 65);
  assert.equal(previousScore(review, []), null);
});
