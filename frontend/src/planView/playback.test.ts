import { describe, expect, it } from "vitest";

import { BASE_STEP_INTERVAL_MS, clampStep, INITIAL_PLAYBACK, type PlaybackState, playbackReducer, stepIntervalMs } from "./playback";

const steps = { stepCount: 3 };
const at = (overrides: Partial<PlaybackState>): PlaybackState => ({ ...INITIAL_PLAYBACK, ...overrides });

describe("clampStep", () => {
  it.each([
    [-1, 0],
    [1.4, 1],
    [7, 2],
  ])("clamps %d to %d", (step, expected) => {
    expect(clampStep(step, steps)).toBe(expected);
  });

  it("is 0 without steps", () => {
    expect(clampStep(4, { stepCount: 0 })).toBe(0);
  });
});

describe("playbackReducer", () => {
  it("toggles play and pause", () => {
    const playing = playbackReducer(at({ step: 1 }), { type: "toggle" }, steps);
    expect(playing).toEqual(at({ step: 1, playing: true }));
    expect(playbackReducer(playing, { type: "toggle" }, steps)).toEqual(at({ step: 1 }));
  });

  it("restarts from step 0 when played from the last step", () => {
    expect(playbackReducer(at({ step: 2 }), { type: "toggle" }, steps)).toEqual(at({ step: 0, playing: true }));
  });

  it("does not play a single step", () => {
    expect(playbackReducer(INITIAL_PLAYBACK, { type: "toggle" }, { stepCount: 1 }).playing).toBe(false);
  });

  it("pauses", () => {
    expect(playbackReducer(at({ playing: true }), { type: "pause" }, steps).playing).toBe(false);
  });

  it("steps forward and back within range, pausing", () => {
    expect(playbackReducer(at({ step: 2, playing: true }), { type: "next" }, steps)).toEqual(at({ step: 2 }));
    expect(playbackReducer(at({ step: 0, playing: true }), { type: "previous" }, steps)).toEqual(at({ step: 0 }));
    expect(playbackReducer(at({ step: 1 }), { type: "next" }, steps).step).toBe(2);
    expect(playbackReducer(at({ step: 1 }), { type: "previous" }, steps).step).toBe(0);
  });

  it("seeks to a clamped step without changing play", () => {
    expect(playbackReducer(at({ playing: true }), { type: "seek", step: 9 }, steps)).toEqual(at({ step: 2, playing: true }));
  });

  it("accepts only positive speeds", () => {
    expect(playbackReducer(INITIAL_PLAYBACK, { type: "speed", speed: 4 }, steps).speed).toBe(4);
    expect(playbackReducer(INITIAL_PLAYBACK, { type: "speed", speed: 0 }, steps).speed).toBe(1);
  });

  it("advances on tick only while playing and stops on the last step", () => {
    expect(playbackReducer(at({ step: 0 }), { type: "tick" }, steps)).toEqual(at({ step: 0 }));
    expect(playbackReducer(at({ step: 0, playing: true }), { type: "tick" }, steps).step).toBe(1);
    expect(playbackReducer(at({ step: 2, playing: true }), { type: "tick" }, steps)).toEqual(at({ step: 2 }));
  });
});

describe("stepIntervalMs", () => {
  it("divides the base interval by the speed", () => {
    expect(stepIntervalMs(2)).toBe(BASE_STEP_INTERVAL_MS / 2);
  });
});
