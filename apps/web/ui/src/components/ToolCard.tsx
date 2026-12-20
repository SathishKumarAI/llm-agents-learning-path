/* One tool call: its name, arguments and result. Closed until the person opens it.
 * Owns: the markup of a tool card. Does not own: when a result arrives (chat.ts applyEvent). */
import type { Item } from "../chat";

type Tool = Extract<Item, { kind: "tool" }>;

export function ToolCard({ tool }: { tool: Tool }) {
  const state = tool.result === undefined ? "running" : tool.error ? "error" : "ok";
  const colour = { running: "text-ctp-yellow", ok: "text-ctp-green", error: "text-ctp-red" }[state];
  return (
    // <details> is closed by default and opens with Enter or Space: no script needed.
    <details className="rounded-lg border border-ctp-surface1 bg-ctp-mantle text-sm">
      <summary className="cursor-pointer select-none px-3 py-2 text-ctp-subtext">
        <span className="font-mono text-ctp-text">{tool.name}</span>{" "}
        <span className={colour}>{state}</span>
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
  );
}
