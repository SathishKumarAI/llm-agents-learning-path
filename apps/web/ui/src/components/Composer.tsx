/* The input at the bottom: the question, Attach, the model picker, Send or Stop, and Retry.
 * Owns: the keys (Enter sends, Shift+Enter is a new line) and the text being typed.
 * Does not own: what Send, Attach, Stop and Retry do (useChat.ts). */
import { type KeyboardEvent, useRef, useState } from "react";
import { UPLOAD_ACCEPT } from "../config";

type Props = {
  busy: boolean;
  uploading: boolean;
  locked: boolean; // the thread waits for Approve or Reject: a new message would be a 409
  canRetry: boolean;
  models: string[];
  model: string;
  onModel: (name: string) => void;
  onSend: (text: string) => void;
  onAttach: (file: File) => void;
  onStop: () => void;
  onRetry: () => void;
};

const button = "rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-50";

export function Composer(props: Props) {
  const [text, setText] = useState("");
  const picker = useRef<HTMLInputElement>(null);
  const blocked = props.busy || props.locked;

  const submit = () => {
    if (blocked || text.trim() === "") return;
    props.onSend(text.trim());
    setText("");
  };
  const onKey = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    // isComposing: the Enter that ends an IME word (Japanese, Chinese) must not send.
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <form
      className="mx-auto w-full max-w-3xl px-4 pb-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <div className="rounded-2xl border border-ctp-surface1 bg-ctp-mantle p-2 focus-within:border-ctp-mauve">
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
        <textarea
          id="question"
          rows={2}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKey}
          placeholder={props.locked ? "Approve or reject the call first." : "Ask the agent..."}
          className="block w-full resize-none bg-transparent px-2 py-1 text-ctp-text placeholder:text-ctp-overlay1 focus:outline-none"
        />
        <div className="flex flex-wrap items-center gap-2 pt-2">
          {/* A real button opens the hidden file input: it takes focus and Enter like any button. */}
          <input
            ref={picker}
            type="file"
            accept={UPLOAD_ACCEPT}
            className="hidden"
            data-testid="file-input"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = ""; // the same file again fires onChange again
              if (file) props.onAttach(file);
            }}
          />
          <button
            type="button"
            disabled={props.uploading}
            onClick={() => picker.current?.click()}
            title="Attach a text or Markdown file. The agent can search it."
            className={`${button} border border-ctp-surface2`}
          >
            Attach
          </button>
          <label htmlFor="model" className="sr-only">
            Model
          </label>
          <select
            id="model"
            value={props.model}
            onChange={(event) => props.onModel(event.target.value)}
            className="min-w-0 max-w-full flex-1 truncate rounded-md border border-ctp-surface1 bg-ctp-base px-2 py-1.5 text-sm sm:flex-none"
          >
            {props.models.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
          <div className="ml-auto flex gap-2">
            {props.canRetry && !blocked && (
              <button
                type="button"
                onClick={props.onRetry}
                className={`${button} border border-ctp-surface2`}
              >
                Retry
              </button>
            )}
            {props.busy ? (
              <button
                type="button"
                onClick={props.onStop}
                className={`${button} bg-ctp-red text-ctp-crust`}
              >
                Stop
              </button>
            ) : (
              <button
                type="submit"
                disabled={blocked || text.trim() === ""}
                className={`${button} bg-ctp-mauve text-ctp-crust`}
              >
                Send
              </button>
            )}
          </div>
        </div>
      </div>
    </form>
  );
}
