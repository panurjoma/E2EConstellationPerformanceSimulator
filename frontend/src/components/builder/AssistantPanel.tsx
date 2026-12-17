import { useState } from "react";
import type { FormEvent } from "react";

import type { ApiClient } from "../../api/client";
import type { AssistantReply, StudyRequest } from "../../api/types";
import { proposalSummary, proposedStudy } from "../../builder/assistant";
import type { ChatTurn } from "../../builder/assistant";
import { messageOf } from "../callApi";

export interface AssistantPanelProps {
  client: ApiClient;
  /** Current builder draft, sent with each message so the agent edits what the user sees. */
  draft: StudyRequest | null;
  onLoad: (study: StudyRequest) => void;
}

/**
 * Scenario generator assistant (ADR-E2EPS-042): a conversation with the Copilot agent behind the API, which can
 * propose a validated study to load into the builder.
 */
export function AssistantPanel({ client, draft, onLoad }: AssistantPanelProps) {
  const [message, setMessage] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [busy, setBusy] = useState(false);

  const onSend = (event: FormEvent) => {
    event.preventDefault();
    const text = message.trim();
    if (text === "" || busy) {
      return;
    }
    setTurns((previous) => [...previous, { role: "user", text }]);
    setMessage("");
    setBusy(true);
    client
      .assistant({ message: text, draft })
      .then(
        (reply) => setTurns((previous) => [...previous, { role: "assistant", reply }]),
        (failure: unknown) => setTurns((previous) => [...previous, { role: "error", text: messageOf(failure) }]),
      )
      .finally(() => setBusy(false));
  };

  const onNewConversation = () => {
    setBusy(true);
    client
      .resetAssistant()
      .then(
        () => setTurns([]),
        (failure: unknown) => setTurns((previous) => [...previous, { role: "error", text: messageOf(failure) }]),
      )
      .finally(() => setBusy(false));
  };

  return (
    <section className="panel assistant" aria-label="Scenario assistant">
      <div className="assistant-head">
        <h3>Scenario assistant</h3>
        <span className="muted">Copilot agent: describe the study to create or the change to make to the draft.</span>
        <button type="button" disabled={busy || turns.length === 0} onClick={onNewConversation}>
          New conversation
        </button>
      </div>
      {turns.length > 0 && (
        <ol className="assistant-log" aria-label="Assistant conversation">
          {turns.map((turn, index) => (
            <li key={index} className={`assistant-turn turn-${turn.role}`}>
              {turn.role === "assistant" ? <AssistantTurn reply={turn.reply} onLoad={onLoad} /> : <p>{turn.text}</p>}
            </li>
          ))}
        </ol>
      )}
      <form className="assistant-form" onSubmit={onSend}>
        <textarea
          aria-label="Message to the assistant"
          rows={3}
          value={message}
          placeholder="For example: add a second gateway in Madrid and route carrier c2 through it"
          onChange={(event) => setMessage(event.target.value)}
        />
        <button type="submit" disabled={busy || message.trim() === ""}>
          {busy ? "Thinking…" : "Send"}
        </button>
      </form>
    </section>
  );
}

function AssistantTurn({ reply, onLoad }: { reply: AssistantReply; onLoad: (study: StudyRequest) => void }) {
  const study = proposedStudy(reply);
  const summary = proposalSummary(reply);
  return (
    <>
      <p className="assistant-reply">{reply.reply}</p>
      {summary !== null && <p className={study !== null && reply.validation?.valid ? "valid" : "error"}>{summary}</p>}
      {study !== null && (
        <button type="button" onClick={() => onLoad(study)}>
          Load into builder
        </button>
      )}
    </>
  );
}
