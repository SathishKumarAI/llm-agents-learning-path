/* Vite: the dev server, the build, and Vitest's settings.
 * Owns: the /api proxy to the agent web API, and the plugins (React, Tailwind).
 * Does not own: the API paths (src/config.ts) or the colours (src/theme.css). */
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { API_BASE } from "./src/config.ts";

// Where `uv run agent-web` listens. Set AGENT_API for another port.
const api = process.env.AGENT_API ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // The page calls /api/threads; the API has /threads. Same origin, so no CORS.
      [API_BASE]: { target: api, rewrite: (path) => path.slice(API_BASE.length) },
    },
  },
  test: { environment: "node" },
});
