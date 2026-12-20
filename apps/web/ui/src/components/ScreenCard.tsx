/* The live browser view: the newest screenshot of the agent's page, and its URL.
 * Owns: the markup of the card. Does not own: when a frame arrives (chat.ts applyEvent). */
import type { Item } from "../chat";

type Screen = Extract<Item, { kind: "screen" }>;

export function ScreenCard({ screen }: { screen: Screen }) {
  return (
    <figure className="overflow-hidden rounded-lg border border-ctp-surface1 bg-ctp-mantle text-sm">
      <figcaption className="flex items-center gap-2 px-3 py-2 text-ctp-subtext">
        <span className="font-medium text-ctp-text">Live view</span>
        <span className="min-w-0 flex-1 truncate font-mono text-xs" title={screen.url}>
          {screen.url}
        </span>
        <span className="shrink-0 text-xs">frame {screen.frames}</span>
      </figcaption>
      {/* A data: URL: the frame is already in the stream, so there is no second request. */}
      <img
        src={`data:image/jpeg;base64,${screen.data}`}
        alt={`The agent's browser at ${screen.url}`}
        className="block h-auto w-full border-t border-ctp-surface1"
      />
    </figure>
  );
}
