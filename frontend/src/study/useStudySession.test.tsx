import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PLAN_VIEW, RUN_RESULT, VALID_REPORT } from "../test/fixtures";
import { useStudySession } from "./useStudySession";

const PART = { name: "x.json", value: {} };
const PARTS = { scenario: PART, plan: PART, time_base: PART };

describe("useStudySession", () => {
  it("builds the study request once every file is loaded", () => {
    const { result } = renderHook(() => useStudySession());
    expect(result.current.study).toBeNull();
    act(() => result.current.replace(PARTS));
    expect(result.current.study).toEqual({ scenario: {}, plan: {}, time_base: {} });
  });

  it("keeps the report, view and run, with the step clamped to the offsets", () => {
    const { result } = renderHook(() => useStudySession());
    act(() => result.current.setReport(VALID_REPORT));
    act(() => result.current.setRun(RUN_RESULT));
    act(() => result.current.dispatchPlayback({ type: "seek", step: 2 }));
    expect(result.current.offsets).toEqual([0, 10, 20]);
    expect(result.current.playback.step).toBe(2);
    act(() => result.current.setView({ ...PLAN_VIEW, offsets_s: [0, 10] }));
    expect(result.current.session).toMatchObject({ report: VALID_REPORT, run: RUN_RESULT });
    expect(result.current.playback.step).toBe(1);
  });

  it("clears the results and rewinds playback when the files are replaced", () => {
    const { result } = renderHook(() => useStudySession());
    act(() => result.current.setView(PLAN_VIEW));
    act(() => result.current.dispatchPlayback({ type: "seek", step: 2 }));
    act(() => result.current.dispatchPlayback({ type: "toggle" }));
    act(() => result.current.replace(PARTS));
    expect(result.current.session.view).toBeNull();
    expect(result.current.playback).toMatchObject({ step: 0, playing: false });
  });
});
