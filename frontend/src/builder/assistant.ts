import type { AssistantReply, StudyRequest } from "../api/types";

/** One turn of the assistant conversation; an assistant turn keeps its reply for the proposal. */
export type ChatTurn = { role: "user"; text: string } | { role: "assistant"; reply: AssistantReply } | { role: "error"; text: string };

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
