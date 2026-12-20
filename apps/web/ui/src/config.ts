/* Every constant of the UI that is not a colour: the API paths, the login rules and the code
 * colour theme.
 * Owns: the strings that must match the API (apps/web/api/agent_web/app.py) and vite.config.ts.
 * Does not own: colours and spaces (theme.css). */

// The dev server sends this prefix to the API and cuts it (vite.config.ts).
export const API_BASE = "/api";

export const paths = {
  login: `${API_BASE}/auth/login`,
  register: `${API_BASE}/auth/register`,
  models: `${API_BASE}/models`,
  threads: `${API_BASE}/threads`,
  thread: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}`,
  messages: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/messages`,
  resume: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/resume`,
  pending: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/pending`,
  files: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/files`,
};

// The sessionStorage key of the login (session.ts), and the API's own rule (config.py
// PASSWORD_MIN_CHARS). The API checks again: the form only helps the person.
export const SESSION_KEY = "agent-web.session";
export const PASSWORD_MIN_CHARS = 12;

// The file picker shows only these. The API checks again (config.py UPLOAD_SUFFIXES): a browser
// can send any file.
export const UPLOAD_ACCEPT = ".md,.markdown,.txt,text/markdown,text/plain";

// Shiki's name for the code colour theme. Light and dark are the same: the page is always dark.
export const CODE_THEME = "catppuccin-mocha";

