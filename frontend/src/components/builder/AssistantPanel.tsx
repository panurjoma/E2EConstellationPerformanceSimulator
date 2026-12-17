import { useRef, useState } from "react";
import type { FormEvent } from "react";

import type { ApiClient } from "../../api/client";
import type { AssistantProgress, AssistantReply, StudyRequest } from "../../api/types";
import { applyProgress, EMPTY_LIVE, finalSteps, liveTail, proposalSummary, proposedStudy, STEP_ICONS } from "../../builder/assistant";
import type { ChatTurn, LiveTurn } from "../../builder/assistant";
import { messageOf } from "../callApi";

export interface AssistantPanelProps {
  client: ApiClient;
  /** Current builder draft, sent with each message so the agent edits what the user sees. */
  draft: StudyRequest | null;
  onLoad: (study: StudyRequest) => void;
}

/**
 * Scenario generator assistant (ADR-E2EPS-042): a conversation with the Copilot agent behind the API, which can
 * propose a validated study to load into the builder. While the agent works, its steps (intent, files read, searches,
 * validations, messages) and the text it is writing stream into the conversation.
 */
export function AssistantPanel({ client, draft, onLoad }: AssistantPanelProps) {
  const [message, setMessage] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState<LiveTurn | null>(null);
  const liveRef = useRef<LiveTurn>(EMPTY_LIVE);

  const onProgress = (progress: AssistantProgress) => {
    liveRef.current = applyProgress(liveRef.current, progress);
    setLive(liveRef.current);
  };

  const onSend = (event: FormEvent) => {
    event.preventDefault();
    const text = message.trim();
    if (text === "" || busy) {
      return;
    }
    setTurns((previous) => [...previous, { role: "user", text }]);
    setMessage("");
    setBusy(true);
    liveRef.current = EMPTY_LIVE;
    setLive(EMPTY_LIVE);
    client
      .assistant({ message: text, draft }, onProgress)
      .then(
        (reply) => {
          const steps = finalSteps(liveRef.current.steps, reply);
          setTurns((previous) => [...previous, { role: "assistant", reply, steps }]);
        },
        (failure: unknown) => setTurns((previous) => [...previous, { role: "error", text: messageOf(failure) }]),
      )
      .finally(() => {
        setLive(null);
        setBusy(false);
      });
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
      {(turns.length > 0 || live !== null) && (
        <ol className="assistant-log" aria-label="Assistant conversation">
          {turns.map((turn, index) => (
            <li key={index} className={`assistant-turn turn-${turn.role}`}>
              {turn.role === "assistant" ? (
                <AssistantTurn reply={turn.reply} steps={turn.steps} onLoad={onLoad} />
              ) : (
                <p>{turn.text}</p>
              )}
            </li>
          ))}
          {live !== null && (
            <li className="assistant-turn turn-live" aria-label="Assistant progress" aria-live="polite">
              <StepList steps={live.steps} />
              {live.text !== "" ? (
                <pre className="assistant-stream">{liveTail(live.text)}</pre>
              ) : (
                <p className="muted">{live.steps.length === 0 ? "Waiting for Copilot…" : "Working…"}</p>
              )}
            </li>
          )}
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

function StepList({ steps }: { steps: AssistantProgress[] }) {
  if (steps.length === 0) {
    return null;
  }
  return (
    <ol className="assistant-steps" aria-label="Assistant steps">
      {steps.map((step, index) => (
        <li key={index} className={`step-${step.kind}`}>
          <span aria-hidden="true">{step.kind === "delta" ? "" : STEP_ICONS[step.kind]}</span> {step.text}
        </li>
      ))}
    </ol>
  );
}

function AssistantTurn({
  reply,
  steps,
  onLoad,
}: {
  reply: AssistantReply;
  steps: AssistantProgress[];
  onLoad: (study: StudyRequest) => void;
}) {
  const study = proposedStudy(reply);
  const summary = proposalSummary(reply);
  return (
    <>
      {steps.length > 0 && (
        <details className="assistant-steps-details">
          <summary>
            {steps.length} step{steps.length === 1 ? "" : "s"}
          </summary>
          <StepList steps={steps} />
        </details>
      )}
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
