/* Every constant of the UI that is not a colour: the API paths and the code colour theme.
 * Owns: the strings that must match the API (apps/web/api/agent_web/app.py) and vite.config.ts.
 * Does not own: colours and spaces (theme.css). */

// The dev server sends this prefix to the API and cuts it (vite.config.ts).
export const API_BASE = "/api";

export const paths = {
  models: `${API_BASE}/models`,
  threads: `${API_BASE}/threads`,
  thread: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}`,
  messages: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/messages`,
  resume: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/resume`,
};

// Shiki's name for the code colour theme. Light and dark are the same: the page is always dark.
export const CODE_THEME = "catppuccin-mocha";

