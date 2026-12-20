/* The thread list: New chat, open a thread, delete a thread; and who is logged in, Log out.
 * Owns: the markup of the list. Does not own: the list itself or the calls (useChat.ts). */
import type { Thread } from "../api";

type Props = {
  threads: Thread[];
  current: string | null;
  onNew: () => void;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
  user: string;
  onLogout: () => void;
};

export function Sidebar({ threads, current, onNew, onOpen, onDelete, user, onLogout }: Props) {
  return (
    <nav aria-label="Chats" className="flex min-h-0 flex-1 flex-col gap-2 p-3">
      <button
        type="button"
        onClick={onNew}
        className="rounded-md bg-ctp-mauve px-3 py-2 text-sm font-medium text-ctp-crust"
      >
        New chat
      </button>
      {/* p-1: a scroll box clips the focus ring of a button at its edge. */}
      <ul className="flex-1 space-y-1 overflow-y-auto p-1">
        {threads.map((thread) => {
          const title = thread.title || "Untitled chat";
          return (
            <li key={thread.id} className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => onOpen(thread.id)}
                aria-current={thread.id === current ? "page" : undefined}
                className="min-w-0 flex-1 truncate rounded-md px-2 py-1.5 text-left text-sm hover:bg-ctp-surface0 aria-[current=page]:bg-ctp-surface0"
              >
                {title}
              </button>
              <button
                type="button"
                aria-label={`Delete chat: ${title}`}
                title="Delete chat"
                onClick={() => {
                  if (window.confirm(`Delete "${title}"? You cannot undo this.`)) {
                    onDelete(thread.id);
                  }
                }}
                className="rounded-md px-2 py-1 text-ctp-subtext hover:text-ctp-red"
              >
                <span aria-hidden="true">×</span>
              </button>
            </li>
          );
        })}
      </ul>
      <div className="flex items-center gap-2 border-t border-ctp-surface0 pt-2 text-sm">
        <span className="min-w-0 flex-1 truncate text-ctp-subtext">{user}</span>
        <button
          type="button"
          onClick={onLogout}
          className="rounded-md px-2 py-1 text-ctp-subtext hover:bg-ctp-surface0 hover:text-ctp-text"
        >
          Log out
        </button>
      </div>
    </nav>
  );
}
