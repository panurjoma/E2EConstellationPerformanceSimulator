import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { BASE_STEP_INTERVAL_MS } from "./playback";
import { usePlayback } from "./usePlayback";

describe("usePlayback", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("advances one step per interval while playing and stops at the end", () => {
    const { result } = renderHook(() => usePlayback(3));
    act(() => result.current.dispatch({ type: "speed", speed: 2 }));
    act(() => result.current.dispatch({ type: "toggle" }));
    act(() => vi.advanceTimersByTime(BASE_STEP_INTERVAL_MS / 2));
    expect(result.current.state.step).toBe(1);
    act(() => vi.advanceTimersByTime(BASE_STEP_INTERVAL_MS));
    expect(result.current.state).toMatchObject({ step: 2, playing: false });
  });

  it("does not advance while paused", () => {
    const { result } = renderHook(() => usePlayback(3));
    act(() => vi.advanceTimersByTime(5 * BASE_STEP_INTERVAL_MS));
    expect(result.current.state.step).toBe(0);
  });
});
