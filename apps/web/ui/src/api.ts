/* Calls to the agent web API (apps/web/api). One function for each route the UI uses.
 * Owns: the requests, their JSON bodies, the token in each request, and an HTTP error as an
 * Error with the API's detail (a 401 also ends the session; a 429 says how long to wait).
 * Does not own: the paths (config.ts), the SSE format (sse.ts), the chat state (useChat.ts) or
 * where the token is kept (session.ts). */
import type { ApiEvent, ApprovalRequest, SavedMessage } from "./chat";
import { paths } from "./config";
import { endSession, getSession, type Session } from "./session";
import { readEvents } from "./sse";

export type Thread = { id: string; title: string; updated: string };
export type Decision = { type: "approve" | "reject" };
export type ThreadFile = { name: string; chunks: number; chars: number };

async function call(url: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  const session = getSession();
  if (session) headers.set("authorization", `Bearer ${session.token}`);
  const response = await fetch(url, { ...init, headers });
  if (!response.ok) {
    // FastAPI sends {"detail": "..."}: a 409 or 422 tells the person what to do.
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    // A 401 with a token: it expired or the server has a new secret. Back to the login page.
    if (response.status === 401 && session) endSession(detail ?? "Log in again.");
    const wait = response.headers.get("retry-after");
    if (response.status === 429 && wait) throw new Error(`Slow down. Try again in ${wait} s.`);
    // 502 comes from the dev proxy (vite.config.ts) when nothing listens on the API's port.
    const hint = response.status === 502 ? ". Is the API running? Start it: uv run agent-web" : "";
    throw new Error(`${response.status}: ${detail ?? response.statusText}${hint}`);
  }
  return response;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});

/** Log in: the token for the next requests. A wrong name or password is a 401 Error. */
export const login = async (name: string, password: string): Promise<Session> => {
  const body = await (await call(paths.login, json({ name, password }))).json();
  return { token: body.access_token, name };
};
export const register = async (name: string, password: string): Promise<void> => {
  await call(paths.register, json({ name, password }));
};

export const listModels = async (): Promise<string[]> => (await call(paths.models)).json();
export const listThreads = async (): Promise<Thread[]> => (await call(paths.threads)).json();
export const newThread = async (): Promise<string> =>
  (await (await call(paths.threads, { method: "POST" })).json()).id;
export const getMessages = async (id: string): Promise<SavedMessage[]> =>
  (await call(paths.messages(id))).json();
export const getPending = async (id: string): Promise<ApprovalRequest[]> =>
  (await (await call(paths.pending(id))).json()).requests;
export const listFiles = async (id: string): Promise<ThreadFile[]> =>
  (await call(paths.files(id))).json();
/** One file into the thread's search. The browser sets the multipart boundary and length. */
export const uploadFile = async (id: string, file: File): Promise<ThreadFile> => {
  const form = new FormData();
  form.append("file", file);
  return (await call(paths.files(id), { method: "POST", body: form })).json();
};
export const deleteThread = async (id: string): Promise<void> => {
  await call(paths.thread(id), { method: "DELETE" });
};

async function* stream(url: string, body: unknown, signal: AbortSignal) {
  const response = await call(url, { ...json(body), signal });
  if (!response.body) throw new Error("The response has no body to stream.");
  yield* readEvents(response.body) as AsyncGenerator<ApiEvent>;
}

/** One turn: POST the question, then the events as they come. */
export const sendMessage = (id: string, text: string, model: string, signal: AbortSignal) =>
  stream(paths.messages(id), { text, model }, signal);

/** The rest of a paused turn: one decision for each paused call. */
export const resume = (id: string, decisions: Decision[], model: string, signal: AbortSignal) =>
  stream(paths.resume(id), { decisions, model }, signal);
