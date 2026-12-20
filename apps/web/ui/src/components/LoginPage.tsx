/* The login page: log in, or make a new user and log in.
 * Owns: the form markup, its two modes and its error text.
 * Does not own: the requests (api.ts) or where the token goes (session.ts). */
import { type FormEvent, useState } from "react";
import * as api from "../api";
import { PASSWORD_MIN_CHARS } from "../config";
import { endNotice, startSession } from "../session";

const field =
  "mt-1 block w-full rounded-md border border-ctp-surface1 bg-ctp-base px-3 py-2 text-ctp-text";

export function LoginPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const notice = endNotice();
  const register = mode === "register";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (register) await api.register(name, password);
      startSession(await api.login(name, password));
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <main className="flex h-full items-center justify-center p-4">
      <form
        onSubmit={(event) => void submit(event)}
        aria-labelledby="login-title"
        className="w-full max-w-sm space-y-4 rounded-2xl border border-ctp-surface1 bg-ctp-mantle p-6"
      >
        <h1 id="login-title" className="text-lg font-semibold">
          {register ? "Make a user" : "Log in to Agent chat"}
        </h1>
        {notice && !error && (
          <p role="status" className="text-sm text-ctp-yellow">
            {notice}
          </p>
        )}
        <label className="block text-sm">
          Name
          <input
            className={field}
            name="username"
            autoComplete="username"
            required
            pattern="[a-z0-9_.\-]{3,40}"
            title="3 to 40 characters: a to z, 0 to 9, dot, dash, underscore"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            className={field}
            type="password"
            name="password"
            autoComplete={register ? "new-password" : "current-password"}
            required
            minLength={register ? PASSWORD_MIN_CHARS : undefined}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && (
          <p role="alert" className="text-sm text-ctp-red">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-ctp-mauve px-3 py-2 text-sm font-medium text-ctp-crust disabled:opacity-60"
        >
          {busy ? "Wait..." : register ? "Make the user and log in" : "Log in"}
        </button>
        <button
          type="button"
          onClick={() => {
            setMode(register ? "login" : "register");
            setError("");
          }}
          className="w-full rounded-md px-3 py-2 text-sm text-ctp-subtext hover:text-ctp-text"
        >
          {register ? "I have a user: log in" : "No user yet? Make one"}
        </button>
      </form>
    </main>
  );
}
