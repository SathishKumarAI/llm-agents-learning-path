/* A paused turn: the calls that wait for the person's yes, with Approve and Reject.
 * Owns: the markup of the question. Does not own: the /resume call (useChat.ts answer). */
import type { Item } from "../chat";

type Approval = Extract<Item, { kind: "approval" }>;
type Props = { card: Approval; busy: boolean; onAnswer: (answer: "approve" | "reject") => void };

const button = "rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-50";

export function ApprovalCard({ card, busy, onAnswer }: Props) {
  const done = card.answer !== undefined;
  return (
    <section
      aria-label="Approval needed"
      className="rounded-lg border-2 border-ctp-mauve bg-ctp-mantle p-3 text-sm"
    >
      <p className="mb-2 font-medium">The agent asks to run:</p>
      {card.requests.map((request, i) => (
        <div key={i} className="mb-2">
          <span className="font-mono text-ctp-mauve">{request.name}</span>
          {/* The policy's question, like "Click 'Buy now' in the browser? ...". A ref like e5
           * says nothing to a person. Only the first line: the default text repeats the args. */}
          {request.description && (
            <p className="my-1 text-ctp-text">{request.description.split("\n")[0]}</p>
          )}
          <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-xs text-ctp-subtext">
            {JSON.stringify(request.args, null, 2)}
          </pre>
        </div>
      ))}
      {done ? (
        <p className={card.answer === "approve" ? "text-ctp-green" : "text-ctp-red"}>
          {card.answer === "approve" ? "Approved." : "Rejected."}
        </p>
      ) : (
        <div className="flex gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => onAnswer("approve")}
            className={`${button} bg-ctp-green text-ctp-crust`}
          >
            Approve
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onAnswer("reject")}
            className={`${button} border border-ctp-red text-ctp-red`}
          >
            Reject
          </button>
        </div>
      )}
    </section>
  );
}
