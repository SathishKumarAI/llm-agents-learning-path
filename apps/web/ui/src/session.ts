/* The login state: the access token, the name of the user, and why the last session ended.
 * Owns: where the token is kept (sessionStorage), startSession(), endSession() and useSession().
 * Does not own: the login request (api.ts) or the login form (components/LoginPage.tsx). */
import { useSyncExternalStore } from "react";
import { SESSION_KEY } from "./config";

export type Session = { token: string; name: string };

// sessionStorage, not localStorage: the token goes when the tab closes. It is still readable by
// any script on the page, so an XSS bug can steal it. The token lives 15 minutes (JWT_TTL_S).
function load(): Session | null {
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null; // storage is off (a private window can refuse it): log in each time
  }
}

let current: Session | null = load();
let notice = ""; // why the last session ended, for the login page
const listeners = new Set<() => void>();

function set(next: Session | null, why: string) {
  current = next;
  notice = why;
  try {
    if (next) window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(next));
    else window.sessionStorage.removeItem(SESSION_KEY);
  } catch {
    // no storage: the session lives in memory only, and a reload asks for a login
  }
  for (const listener of listeners) listener();
}

export const getSession = (): Session | null => current;
export const endNotice = (): string => notice;
export const startSession = (session: Session) => set(session, "");
/** Log out (why = "") or end the session after a 401 (why = the API's reason). */
export const endSession = (why = "") => set(null, why);

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** The session, and a new render when it starts or ends. */
export const useSession = () => useSyncExternalStore(subscribe, getSession);
