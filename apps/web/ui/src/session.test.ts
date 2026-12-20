// @vitest-environment jsdom
/* Tests for session.ts and the token handling in api.ts: start, end, 401 and 429. */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { SESSION_KEY } from "./config";
import { endNotice, endSession, getSession, startSession } from "./session";

const reply = (status: number, body: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", ...headers } });

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  endSession();
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => vi.unstubAllGlobals());

const sentAuth = () => new Headers(fetchMock.mock.calls.at(-1)?.[1]?.headers).get("authorization");

describe("session", () => {
  it("keeps the token in sessionStorage and removes it at log out", () => {
    startSession({ token: "t1", name: "ada" });
    expect(JSON.parse(sessionStorage.getItem(SESSION_KEY) ?? "")).toEqual({ token: "t1", name: "ada" });
    endSession();
    expect(sessionStorage.getItem(SESSION_KEY)).toBeNull();
    expect(getSession()).toBeNull();
    expect(endNotice()).toBe("");
  });

  it("login sends no token, and the next request sends the new one", async () => {
    fetchMock.mockResolvedValueOnce(reply(200, { access_token: "abc", token_type: "bearer" }));
    const session = await api.login("ada", "correct horse battery");
    expect(sentAuth()).toBeNull();
    expect(session).toEqual({ token: "abc", name: "ada" });
    startSession(session);
    fetchMock.mockResolvedValueOnce(reply(200, []));
    await api.listThreads();
    expect(sentAuth()).toBe("Bearer abc");
  });

  it("a 401 with a token ends the session with the API's reason", async () => {
    startSession({ token: "old", name: "ada" });
    fetchMock.mockResolvedValueOnce(reply(401, { detail: "Your session ended. Log in again." }));
    await expect(api.listThreads()).rejects.toThrow("401: Your session ended. Log in again.");
    expect(getSession()).toBeNull();
    expect(endNotice()).toBe("Your session ended. Log in again.");
  });

  it("a wrong password is an error on the login page and starts no session", async () => {
    fetchMock.mockResolvedValueOnce(reply(401, { detail: "Wrong name or password." }));
    await expect(api.login("ada", "x".repeat(12))).rejects.toThrow("Wrong name or password.");
    expect(getSession()).toBeNull();
    expect(endNotice()).toBe("");
  });

  it("a 429 says slow down with the wait from Retry-After", async () => {
    startSession({ token: "t1", name: "ada" });
    fetchMock.mockResolvedValueOnce(reply(429, { detail: "Slow down." }, { "retry-after": "6" }));
    await expect(api.listThreads()).rejects.toThrow("Slow down. Try again in 6 s.");
    expect(getSession()).not.toBeNull(); // a 429 does not log you out
  });
});
