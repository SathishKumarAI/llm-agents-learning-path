/* The page layout: the login page, or the sidebar, the conversation and the input. On a phone
 * the sidebar is a panel that the Menu button opens.
 * Owns: the layout and the open state of that panel. Does not own: chat state (useChat.ts) or
 * the login state (session.ts). */
import { useState } from "react";
import { lastQuestion, waitsForApproval } from "./chat";
import { Composer } from "./components/Composer";
import { FileList } from "./components/FileList";
import { LoginPage } from "./components/LoginPage";
import { MessageList } from "./components/MessageList";
import { Sidebar } from "./components/Sidebar";
import { endSession, useSession } from "./session";
import { useChat } from "./useChat";

export function App() {
  const session = useSession();
  // The chat mounts only after a login, so its first requests already have the token.
  return session ? <Chat user={session.name} /> : <LoginPage />;
}

function Chat({ user }: { user: string }) {
  const chat = useChat();
  const [menu, setMenu] = useState(false); // phone width only: md and up always show the sidebar
  const openThread = (id: string | null) => {
    setMenu(false);
    void chat.open(id);
  };

  return (
    <div className="flex h-full overflow-hidden">
      <aside
        className={`${menu ? "fixed inset-0 z-10 flex" : "hidden"} flex-col bg-ctp-mantle md:static md:flex md:w-64 md:shrink-0 md:border-r md:border-ctp-surface0`}
      >
        <button
          type="button"
          onClick={() => setMenu(false)}
          className="mx-3 mt-3 self-start rounded-md px-2 py-1 text-sm text-ctp-subtext md:hidden"
        >
          Close menu
        </button>
        <Sidebar
          threads={chat.threads}
          current={chat.threadId}
          onNew={() => openThread(null)}
          onOpen={openThread}
          onDelete={(id) => void chat.remove(id)}
          user={user}
          onLogout={() => {
            chat.stop();
            window.history.replaceState(null, "", window.location.pathname); // no thread in the URL
            endSession();
          }}
        />
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-2 border-b border-ctp-surface0 px-3 py-2 md:hidden">
          <button
            type="button"
            onClick={() => setMenu(true)}
            aria-expanded={menu}
            className="rounded-md px-2 py-1 text-sm text-ctp-subtext"
          >
            Menu
          </button>
          <span className="truncate text-sm">Agent chat</span>
        </header>
        {chat.problem && (
          <p role="alert" className="bg-ctp-surface0 px-4 py-2 text-sm text-ctp-red">
            {chat.problem}
          </p>
        )}
        <div className="min-h-0 flex-1 overflow-y-auto">
          <MessageList items={chat.items} busy={chat.busy} onAnswer={chat.answer} />
        </div>
        <FileList files={chat.files} uploading={chat.uploading} />
        <Composer
          busy={chat.busy}
          uploading={chat.uploading}
          locked={waitsForApproval(chat.items)}
          canRetry={lastQuestion(chat.items) !== null}
          models={chat.models}
          model={chat.model}
          onModel={chat.setModel}
          onSend={(text) => void chat.send(text)}
          onAttach={(file) => void chat.attach(file)}
          onStop={chat.stop}
          onRetry={chat.retry}
        />
      </main>
    </div>
  );
}
