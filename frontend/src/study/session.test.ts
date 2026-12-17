import { describe, expect, it } from "vitest";

import { PLAN_VIEW, RUN_RESULT, VALID_REPORT } from "../test/fixtures";
import { EMPTY_SESSION, sessionOffsets, sessionReducer } from "./session";

const PARTS = { plan: { name: "plan.json", value: {} } };

describe("sessionReducer", () => {
  it("stores the report, view and run", () => {
    const withReport = sessionReducer(EMPTY_SESSION, { type: "report", report: VALID_REPORT });
    const withView = sessionReducer(withReport, { type: "view", view: PLAN_VIEW });
    const withRun = sessionReducer(withView, { type: "run", run: RUN_RESULT });
    expect(withRun).toEqual({ parts: {}, report: VALID_REPORT, view: PLAN_VIEW, run: RUN_RESULT });
  });

  it("clears every result when the files are replaced", () => {
    const full = { parts: {}, report: VALID_REPORT, view: PLAN_VIEW, run: RUN_RESULT };
    expect(sessionReducer(full, { type: "replace", parts: PARTS })).toEqual({ ...EMPTY_SESSION, parts: PARTS });
  });
});

describe("sessionOffsets", () => {
  it("takes the plan view offsets, else the run offsets, else none", () => {
    const view = { ...PLAN_VIEW, offsets_s: [0, 5] };
    expect(sessionOffsets({ ...EMPTY_SESSION, view, run: RUN_RESULT })).toEqual([0, 5]);
    expect(sessionOffsets({ ...EMPTY_SESSION, run: RUN_RESULT })).toEqual([0, 10, 20]);
    expect(sessionOffsets(EMPTY_SESSION)).toEqual([]);
  });
});
