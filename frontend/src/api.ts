import type {
  ChatTurn,
  Health,
  History,
  PRResult,
  Review,
  Tree,
} from "./types";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new Error(
      "Cannot reach the backend. Start FastAPI on port 8001 and try again.",
    );
  }
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail))
        message = body.detail.map((d: { msg: string }) => d.msg).join(" ");
    } catch {
      /* Retain the HTTP error when the response is not JSON. */
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}
const post = <T>(path: string, data: unknown) =>
  request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
export const api = {
  health: () => request<Health>("/health"),
  history: (offset = 0) =>
    request<History>(`/reviews?limit=50&offset=${offset}`),
  getReview: (id: string) => request<Review>(`/reviews/${id}`),
  review: (filename: string, code: string, include_ai: boolean) =>
    post<Review>("/reviews", { filename, code, include_ai }),
  chatHistory: (id: string) => request<ChatTurn[]>(`/reviews/${id}/chat`),
  ask: (id: string, question: string) =>
    post<ChatTurn>(`/reviews/${id}/chat`, { question }),
  tree: (repository: string, ref: string) =>
    post<Tree>("/github/tree", { repository, ref }),
  reviewFile: (
    repository: string,
    path: string,
    ref: string,
    include_ai: boolean,
  ) =>
    post<Review>("/github/review-file", { repository, path, ref, include_ai }),
  reviewPR: (repository: string, number: number, include_ai: boolean) =>
    post<PRResult>("/github/review-pr", {
      repository,
      number,
      include_ai,
      max_files: 3,
    }),
};
