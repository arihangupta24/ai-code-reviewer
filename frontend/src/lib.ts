import type { Review, ReviewSummary } from "./types";

export function languageFor(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase();
  return ext === "py"
    ? "Python"
    : ["ts", "tsx"].includes(ext ?? "")
      ? "TypeScript"
      : "JavaScript";
}
export function scoreTone(score: number | null): string {
  return score === null
    ? "neutral"
    : score >= 80
      ? "good"
      : score >= 55
        ? "moderate"
        : "poor";
}
export function previousScore(
  review: Review,
  history: ReviewSummary[],
): number | null {
  const family = review.origin.split("@")[0];
  const previous = history.find(
    (item) =>
      item.id !== review.id &&
      item.filename === review.filename &&
      item.origin.split("@")[0] === family &&
      item.created_at < review.created_at &&
      item.score !== null,
  );
  return previous?.score ?? null;
}
export function formatDate(date: string): string {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
}
export function downloadText(
  filename: string,
  text: string,
  type = "text/plain",
): void {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const SAMPLE = `import json
import subprocess

API_TOKEN = "demo-token-not-a-real-secret"


def find_orders(connection, customer_id):
    query = f"SELECT * FROM orders WHERE customer_id = '{customer_id}'"
    return connection.execute(query).fetchall()


def average_order_value(orders):
    total = 0
    for order in orders:
        total += order["amount"]
    return total / len(orders)


def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags


def run_report(command):
    subprocess.run(command, shell=True)
`;
