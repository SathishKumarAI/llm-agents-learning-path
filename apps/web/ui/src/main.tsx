/* The entry point: mount the app and load the theme.
 * Owns: nothing but the start. Does not own: state (useChat.ts) or layout (App.tsx). */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./theme.css";

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
