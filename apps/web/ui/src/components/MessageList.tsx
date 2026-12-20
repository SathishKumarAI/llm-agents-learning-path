/* The conversation: each item as a bubble, Markdown, a tool card, an approval, a live view or a
 * notice.
 * Owns: which component shows which item, and the scroll to the newest item.
 * Does not own: the items (useChat.ts) or the Markdown parser (streamdown). */
import { createCodePlugin } from "@streamdown/code";
import { useEffect, useRef } from "react";
import { Streamdown } from "streamdown";
import { type Item, usageText } from "../chat";
import { CODE_THEME } from "../config";
import { ApprovalCard } from "./ApprovalCard";
import { ScreenCard } from "./ScreenCard";
import { ToolCard } from "./ToolCard";

const code = createCodePlugin({ themes: [CODE_THEME, CODE_THEME] });

type Props = { items: Item[]; busy: boolean; onAnswer: (answer: "approve" | "reject") => void };

export function MessageList({ items, busy, onAnswer }: Props) {
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // Braces: Chromium's scrollIntoView now returns a Promise, and an effect may return only
    // a clean-up function. The short arrow form crashed the list ("destroy is not a function").
    end.current?.scrollIntoView({ block: "end" });
  }, [items]);

  if (items.length === 0) {
    return <p className="mt-24 text-center text-ctp-subtext">Ask a question to start a chat.</p>;
  }
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-6">
      {items.map((item, i) => {
        switch (item.kind) {
          case "user":
            return (
              <p
                key={i}
                className="ml-auto max-w-[85%] whitespace-pre-wrap break-words rounded-2xl bg-ctp-surface0 px-4 py-2"
              >
                {item.text}
              </p>
            );
          case "assistant":
            return (
              <div key={i} className="min-w-0 break-words leading-relaxed">
                <Streamdown
                  plugins={{ code }}
                  shikiTheme={[CODE_THEME, CODE_THEME]}
                  isAnimating={busy && i === items.length - 1}
                >
                  {item.text}
                </Streamdown>
              </div>
            );
          case "tool":
            return <ToolCard key={i} tool={item} />;
          case "approval":
            return <ApprovalCard key={i} card={item} busy={busy} onAnswer={onAnswer} />;
          case "screen":
            return <ScreenCard key={i} screen={item} />;
          case "notice":
            return (
              <p key={i} className="text-sm text-ctp-subtext">
                {item.text}
              </p>
            );
          case "usage":
            return (
              <p key={i} className="text-xs text-ctp-overlay1">
                {usageText(item)}
              </p>
            );
          case "error":
            return (
              <p key={i} role="alert" className="rounded-lg border border-ctp-red px-3 py-2 text-sm text-ctp-red">
                {item.text}
              </p>
            );
        }
      })}
      {/* h-10: the scroll to the end stops at this anchor, so the list's own bottom padding
       * never showed. On a 375 px phone the last card then sat 17 px from the input. */}
      <div ref={end} className="h-10 shrink-0" />
    </div>
  );
}
