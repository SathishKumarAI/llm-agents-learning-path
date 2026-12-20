/* The chat's behaviour: which thread is open, its items, the stream, Stop, Retry, approvals.
 * Owns: all React state of the app and every call to api.ts.
 * Does not own: how events change the items (chat.ts) or any markup (App.tsx, components/). */
import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "./api";
import { type ApiEvent, applyEvent, fromHistory, type Item, lastQuestion } from "./chat";

export function useChat() {
  const [threads, setThreads] = useState<api.Thread[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [problem, setProblem] = useState(""); // a failed list, load or delete; not a turn
  const controller = useRef<AbortController | null>(null);

  const refreshThreads = useCallback(() => {
    api.listThreads().then(setThreads, (e: Error) => setProblem(e.message));
  }, []);

  useEffect(() => {
    refreshThreads();
    api.listModels().then((names) => {
      setModels(names);
      setModel(names[0] ?? "");
    }, (e: Error) => setProblem(e.message));
  }, [refreshThreads]);

  /** Read one stream into the items. Stop aborts it; that is a notice, not an error. */
  const run = useCallback(
    async (start: (signal: AbortSignal) => AsyncGenerator<ApiEvent>) => {
      const abort = new AbortController();
      controller.current = abort;
      setBusy(true);
      const mine = () => controller.current === abort; // false after open() took over
      try {
        for await (const event of start(abort.signal)) {
          if (mine()) setItems((now) => applyEvent(now, event));
        }
      } catch (error) {
        const text = abort.signal.aborted ? "Stopped." : (error as Error).message;
        if (mine()) setItems((now) => [...now, { kind: abort.signal.aborted ? "notice" : "error", text }]);
      } finally {
        if (mine()) {
          controller.current = null;
          setBusy(false);
        }
        refreshThreads(); // a first message makes a new row; a turn changes the order
      }
    },
    [refreshThreads],
  );

  const send = useCallback(
    async (text: string, keep?: Item[]) => {
      let id = threadId;
      if (id === null) {
        try {
          id = await api.newThread();
        } catch (error) {
          setProblem((error as Error).message);
          return;
        }
        setThreadId(id);
      }
      const thread = id;
      setItems((now) => [...(keep ?? now), { kind: "user", text }]);
      await run((signal) => api.sendMessage(thread, text, model, signal));
    },
    [threadId, model, run],
  );

  const stop = useCallback(() => controller.current?.abort(), []);

  /** Send the last question again. The items after it go; the thread on the server keeps them. */
  const retry = useCallback(() => {
    const last = lastQuestion(items);
    if (last) void send(last.text, last.before);
  }, [items, send]);

  const answer = useCallback(
    (decision: api.Decision["type"]) => {
      const at = items.findLastIndex((item) => item.kind === "approval");
      const card = items[at];
      if (threadId === null || card?.kind !== "approval") return;
      setItems((now) => now.map((item, i) => (i === at ? { ...card, answer: decision } : item)));
      const decisions = card.requests.map(() => ({ type: decision })); // one for each paused call
      void run((signal) => api.resume(threadId, decisions, model, signal));
    },
    [items, threadId, model, run],
  );

  const open = useCallback(async (id: string | null) => {
    const old = controller.current;
    controller.current = null; // the old thread's stream must not write into the new one
    old?.abort();
    setBusy(false);
    setThreadId(id);
    setProblem("");
    setItems([]);
    if (id === null) return;
    try {
      setItems(fromHistory(await api.getMessages(id)));
    } catch (error) {
      setProblem((error as Error).message);
    }
  }, []);

  const remove = useCallback(
    async (id: string) => {
      try {
        await api.deleteThread(id);
        if (id === threadId) await open(null);
      } catch (error) {
        setProblem((error as Error).message);
      }
      refreshThreads();
    },
    [threadId, open, refreshThreads],
  );

  return { threads, threadId, items, busy, models, model, setModel, problem,
    send, stop, retry, answer, open, remove };
}
