import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import type { StudyRequest } from "../api/types";
import { fakeClient, VALID_REPORT } from "../test/fixtures";
import { useDraftValidation } from "./useDraftValidation";

const STUDY: StudyRequest = { scenario: {}, plan: {}, time_base: {} };

describe("useDraftValidation", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("is idle without a study", () => {
    const client = fakeClient();
    const { result } = renderHook(() => useDraftValidation(client, null));
    expect(result.current).toEqual({ report: null, error: null, pending: false });
  });

  it("validates after the delay and only the last of quick edits", async () => {
    const validate = vi.fn(() => Promise.resolve(VALID_REPORT));
    const client = fakeClient({ validate });
    const { result, rerender } = renderHook(({ study }) => useDraftValidation(client, study, 100), { initialProps: { study: STUDY } });
    expect(result.current.pending).toBe(true);
    const edited = { ...STUDY, plan: { entries: [] } };
    rerender({ study: edited });
    await act(() => vi.advanceTimersByTimeAsync(100));
    expect(validate).toHaveBeenCalledOnce();
    expect(validate).toHaveBeenCalledWith(edited);
    expect(result.current).toEqual({ report: VALID_REPORT, error: null, pending: false });
  });

  it("drops the answer of a superseded draft", async () => {
    let resolveFirst = (_value: typeof VALID_REPORT) => undefined as void;
    const validate = vi
      .fn()
      .mockImplementationOnce(() => new Promise((resolve) => (resolveFirst = resolve)))
      .mockImplementationOnce(() => new Promise(() => undefined));
    const client = fakeClient({ validate });
    const { result, rerender } = renderHook(({ study }) => useDraftValidation(client, study, 10), { initialProps: { study: STUDY } });
    await act(() => vi.advanceTimersByTimeAsync(10));
    rerender({ study: { ...STUDY } });
    await act(async () => {
      resolveFirst(VALID_REPORT);
      await vi.advanceTimersByTimeAsync(10);
    });
    expect(result.current).toEqual({ report: null, error: null, pending: true });
  });

  it("reports a malformed study with its field errors, and an unreachable API", async () => {
    const report = { ...VALID_REPORT, valid: false };
    const client = fakeClient({ validate: () => Promise.reject(new ApiError({ status: 422, message: "bad field", validation: report })) });
    const { result } = renderHook(() => useDraftValidation(client, STUDY, 10));
    await act(() => vi.advanceTimersByTimeAsync(10));
    expect(result.current).toMatchObject({ report, error: "bad field", pending: false });

    const down = fakeClient({ validate: () => Promise.reject(new Error("offline")) });
    const second = renderHook(() => useDraftValidation(down, STUDY, 10));
    await act(() => vi.advanceTimersByTimeAsync(10));
    expect(second.result.current).toMatchObject({ report: null, error: "offline" });
  });
});
