import { describe, expect, it } from "vitest";

import { draftParts, isEdited } from "./draft";

const STUDY = { scenario: { a: 1 }, plan: { b: 2 }, time_base: { c: 3 } };

describe("draft", () => {
  it("gives named session files that are copies of the draft", () => {
    const parts = draftParts(STUDY, "builder");
    expect(parts.plan).toEqual({ name: "builder plan.json", value: { b: 2 } });
    expect(parts.scenario.value).not.toBe(STUDY.scenario);
  });

  it("tells an edited draft from its reference", () => {
    expect(isEdited(STUDY, structuredClone(STUDY))).toBe(false);
    expect(isEdited({ ...STUDY, plan: { b: 3 } }, STUDY)).toBe(true);
    expect(isEdited(null, null)).toBe(false);
  });
});
