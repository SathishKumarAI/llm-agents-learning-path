/* One tool call: its name, its main argument, its result, and for search_files the sources.
 * Closed until the person opens it.
 * Owns: the markup of a tool card. Does not own: when a result arrives (chat.ts applyEvent). */
import { type Item, sourcesOf } from "../chat";

type Tool = Extract<Item, { kind: "tool" }>;

export function ToolCard({ tool }: { tool: Tool }) {
  const state = tool.result === undefined ? "running" : tool.error ? "error" : "ok";
  const colour = { running: "text-ctp-yellow", ok: "text-ctp-green", error: "text-ctp-red" }[state];
  // The first text argument (a query, a URL, a path) says what the call is about, closed or open.
  const hint = Object.values(tool.args).find((value) => typeof value === "string") as string | undefined;
  const sources = tool.name === "search_files" && !tool.error ? sourcesOf(tool.result ?? "") : [];
  return (
    <div className="rounded-lg border border-ctp-surface1 bg-ctp-mantle text-sm">
      {/* <details> is closed by default and opens with Enter or Space: no script needed. */}
      <details>
        <summary className="flex cursor-pointer select-none items-baseline gap-2 px-3 py-2 text-ctp-subtext">
          <span className="font-mono text-ctp-text">{tool.name}</span>
          {hint && <span className="min-w-0 flex-1 truncate font-mono text-xs">{hint}</span>}
          <span className={`ml-auto shrink-0 ${colour}`}>{state}</span>
        </summary>
        <div className="space-y-2 border-t border-ctp-surface1 px-3 py-2">
          <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-xs">
            {JSON.stringify(tool.args, null, 2)}
          </pre>
          {tool.result !== undefined && (
            <pre
              className={`max-h-64 overflow-auto whitespace-pre-wrap break-words font-mono text-xs ${colour}`}
            >
              {tool.result}
            </pre>
          )}
        </div>
      </details>
      {sources.length > 0 && (
        <ul aria-label="Sources" className="flex flex-wrap gap-1 border-t border-ctp-surface1 px-3 py-2">
          {sources.map((source) => (
            <li key={source} className="rounded bg-ctp-surface0 px-1.5 py-0.5 font-mono text-xs">
              {source}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
