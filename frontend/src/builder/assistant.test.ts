import { describe, expect, it } from "vitest";

import type { AssistantReply } from "../api/types";
import { VALID_REPORT, violation } from "../test/fixtures";
import { applyProgress, EMPTY_LIVE, finalSteps, liveTail, proposalSummary, proposedStudy } from "./assistant";

const STUDY = { scenario: { a: 1 }, plan: { b: 2 }, time_base: { c: 3 } };
const CLEAN = { valid: true, violations: [], counts: {} };

const reply = (overrides: Partial<AssistantReply> = {}): AssistantReply => ({ reply: "Done.", proposal: null, validation: null, errors: [], ...overrides });

describe("proposedStudy", () => {
  it("returns the proposal once it parses and validates", () => {
    expect(proposedStudy(reply({ proposal: { ...STUDY }, validation: VALID_REPORT }))).toEqual(STUDY);
  });

  it("returns null without proposal, with parse errors or without validation", () => {
    expect(proposedStudy(reply())).toBeNull();
    expect(proposedStudy(reply({ proposal: { plan: {} }, errors: ["missing key 'scenario'"] }))).toBeNull();
    expect(proposedStudy(reply({ proposal: { ...STUDY } }))).toBeNull();
  });
});

describe("proposalSummary", () => {
  it("is null when nothing is proposed", () => {
    expect(proposalSummary(reply())).toBeNull();
  });

  it("lists the parse errors", () => {
    expect(proposalSummary(reply({ errors: ["a", "b"] }))).toBe("Proposal does not parse: a; b");
  });

  it("states valid, valid with warnings, and rejected", () => {
    expect(proposalSummary(reply({ validation: CLEAN }))).toBe("Proposed study is valid");
    const one = [violation({ message: "x" })];
    expect(proposalSummary(reply({ validation: VALID_REPORT }))).toBe("Proposed study is valid with 1 warning");
    expect(proposalSummary(reply({ validation: { ...VALID_REPORT, violations: [...one, ...one] } }))).toBe("Proposed study is valid with 2 warnings");
    expect(proposalSummary(reply({ validation: { ...VALID_REPORT, valid: false, violations: one } }))).toBe(
      "Proposed study is rejected by the validator (1 violation)",
    );
    expect(proposalSummary(reply({ validation: { ...VALID_REPORT, valid: false, violations: [...one, ...one] } }))).toBe(
      "Proposed study is rejected by the validator (2 violations)",
    );
  });
});

describe("applyProgress", () => {
  it("extends the text with deltas and closes it with any other step", () => {
    const writing = applyProgress(applyProgress(EMPTY_LIVE, { kind: "delta", text: "Hel" }), { kind: "delta", text: "lo" });
    expect(writing).toEqual({ steps: [], text: "Hello" });
    expect(applyProgress(writing, { kind: "tool", text: "Reading a.py" })).toEqual({ steps: [{ kind: "tool", text: "Reading a.py" }], text: "" });
  });

  it("skips a step that repeats the previous one", () => {
    const once = applyProgress(EMPTY_LIVE, { kind: "intent", text: "Drafting" });
    expect(applyProgress(once, { kind: "intent", text: "Drafting" }).steps).toHaveLength(1);
    expect(applyProgress(once, { kind: "tool", text: "Drafting" }).steps).toHaveLength(2);
  });
});

describe("finalSteps", () => {
  it("drops the message the reply already shows", () => {
    const steps = [
      { kind: "tool" as const, text: "Reading a.py" },
      { kind: "message" as const, text: "Checking." },
      { kind: "message" as const, text: "Done." },
    ];
    expect(finalSteps(steps, reply({ reply: " Done. " }))).toEqual(steps.slice(0, 2));
  });
});

describe("liveTail", () => {
  it("keeps short text and shows the end of long text", () => {
    expect(liveTail("abc", 5)).toBe("abc");
    expect(liveTail("abcdefgh", 3)).toBe("…fgh");
  });
});
