/* The chat's behaviour: which thread is open, its items and files, the stream, Stop, Retry,
 * approvals and uploads.
 * Owns: all React state of the app and every call to api.ts.
 * Does not own: how events change the items (chat.ts) or any markup (App.tsx, components/). */
import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "./api";
import {
  type ApiEvent,
  applyEvent,
  fromHistory,
  type Item,
  lastQuestion,
  withPending,
} from "./chat";

export function useChat() {
  const [threads, setThreads] = useState<api.Thread[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [files, setFiles] = useState<api.ThreadFile[]>([]);
  const [uploading, setUploading] = useState(false);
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

  /** The open thread's id. A new chat gets one from the API at its first message or file. */
  const ensureThread = useCallback(async (): Promise<string | null> => {
    if (threadId !== null) return threadId;
    try {
      const id = await api.newThread();
      setThreadId(id);
      return id;
    } catch (error) {
      setProblem((error as Error).message);
      return null;
    }
  }, [threadId]);

  const send = useCallback(
    async (text: string, keep?: Item[]) => {
      const thread = await ensureThread();
      if (thread === null) return;
      setItems((now) => [...(keep ?? now), { kind: "user", text }]);
      await run((signal) => api.sendMessage(thread, text, model, signal));
    },
    [ensureThread, model, run],
  );

  /** Put one file into the thread's search. A refusal (type, size) shows in the banner. */
  const attach = useCallback(
    async (file: File) => {
      const thread = await ensureThread();
      if (thread === null) return;
      setUploading(true);
      setProblem("");
      try {
        const row = await api.uploadFile(thread, file);
        setFiles((now) => [...now, row]);
      } catch (error) {
        setProblem((error as Error).message);
      } finally {
        setUploading(false);
      }
    },
    [ensureThread],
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
    setFiles([]);
    if (id === null) return;
    try {
      const [saved, pending, attached] = await Promise.all([
        api.getMessages(id),
        api.getPending(id),
        api.listFiles(id),
      ]);
      setItems(withPending(fromHistory(saved), pending));
      setFiles(attached);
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

  // The open thread is in the URL (#<id>), so a reload opens it again: with its approval card.
  useEffect(() => {
    const id = decodeURIComponent(window.location.hash.slice(1));
    if (id) void open(id);
  }, [open]);
  useEffect(() => {
    const hash = threadId === null ? "" : `#${encodeURIComponent(threadId)}`;
    window.history.replaceState(null, "", `${window.location.pathname}${hash}`);
  }, [threadId]);

  return { threads, threadId, items, files, uploading, busy, models, model, setModel, problem,
    send, attach, stop, retry, answer, open, remove };
}
