import type { AssistantProgress, AssistantReply, StudyRequest } from "../api/types";

/** One turn of the assistant conversation; an assistant turn keeps its reply for the proposal and the steps it took. */
export type ChatTurn =
  | { role: "user"; text: string }
  | { role: "assistant"; reply: AssistantReply; steps: AssistantProgress[] }
  | { role: "error"; text: string };

/** The turn in progress: the steps so far and the text the agent is writing now. */
export interface LiveTurn {
  steps: AssistantProgress[];
  text: string;
}

export const EMPTY_LIVE: LiveTurn = { steps: [], text: "" };

export const STEP_ICONS: Record<Exclude<AssistantProgress["kind"], "delta">, string> = { intent: "🎯", message: "💬", tool: "🔧" };

/** ``live`` after one progress event: text chunks extend the current text, any other step closes it. */
export function applyProgress(live: LiveTurn, progress: AssistantProgress): LiveTurn {
  if (progress.kind === "delta") {
    return { ...live, text: live.text + progress.text };
  }
  const previous = live.steps[live.steps.length - 1];
  const repeated = previous !== undefined && previous.kind === progress.kind && previous.text === progress.text;
  return { steps: repeated ? live.steps : [...live.steps, progress], text: "" };
}

/** Steps to keep with the finished turn, without the final message the reply already shows. */
export function finalSteps(steps: AssistantProgress[], reply: AssistantReply): AssistantProgress[] {
  const shown = reply.reply.trim();
  return steps.filter((step) => !(step.kind === "message" && step.text === shown));
}

/** End of the text being written, so a long study streams as a short moving tail. */
export function liveTail(text: string, limit = 600): string {
  return text.length <= limit ? text : `…${text.slice(text.length - limit)}`;
}

/** The proposed study when it parses into a study (scenario, plan and time base), otherwise ``null``. */
export function proposedStudy(reply: AssistantReply): StudyRequest | null {
  const proposal = reply.proposal;
  if (proposal === null || reply.errors.length > 0 || reply.validation === null) {
    return null;
  }
  return proposal as unknown as StudyRequest;
}

/** One-line state of the proposal of ``reply``, or ``null`` when it proposes nothing. */
export function proposalSummary(reply: AssistantReply): string | null {
  if (reply.errors.length > 0) {
    return `Proposal does not parse: ${reply.errors.join("; ")}`;
  }
  if (reply.validation === null) {
    return null;
  }
  const flagged = reply.validation.violations.length;
  if (!reply.validation.valid) {
    return `Proposed study is rejected by the validator (${flagged} violation${flagged === 1 ? "" : "s"})`;
  }
  return flagged === 0 ? "Proposed study is valid" : `Proposed study is valid with ${flagged} warning${flagged === 1 ? "" : "s"}`;
}
