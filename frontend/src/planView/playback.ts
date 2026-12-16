export const SPEEDS = [0.5, 1, 2, 4, 8] as const;
export const BASE_STEP_INTERVAL_MS = 1000;

export interface PlaybackState {
  step: number;
  playing: boolean;
  speed: number;
}

export type PlaybackAction =
  | { type: "toggle" }
  | { type: "pause" }
  | { type: "next" }
  | { type: "previous" }
  | { type: "seek"; step: number }
  | { type: "speed"; speed: number }
  | { type: "tick" };

export const INITIAL_PLAYBACK: PlaybackState = { step: 0, playing: false, speed: 1 };

export function clampStep(step: number, { stepCount }: { stepCount: number }): number {
  return Math.min(Math.max(Math.round(step), 0), Math.max(stepCount - 1, 0));
}

/** Next playback state; a tick on the last step stops, and play from the last step restarts at step 0. */
export function playbackReducer(state: PlaybackState, action: PlaybackAction, { stepCount }: { stepCount: number }): PlaybackState {
  const last = Math.max(stepCount - 1, 0);
  switch (action.type) {
    case "toggle":
      if (state.playing) {
        return { ...state, playing: false };
      }
      return { ...state, playing: stepCount > 1, step: state.step >= last ? 0 : state.step };
    case "pause":
      return { ...state, playing: false };
    case "next":
      return { ...state, playing: false, step: clampStep(state.step + 1, { stepCount }) };
    case "previous":
      return { ...state, playing: false, step: clampStep(state.step - 1, { stepCount }) };
    case "seek":
      return { ...state, step: clampStep(action.step, { stepCount }) };
    case "speed":
      return { ...state, speed: action.speed > 0 ? action.speed : state.speed };
    case "tick":
      if (!state.playing) {
        return state;
      }
      return state.step >= last ? { ...state, playing: false } : { ...state, step: state.step + 1 };
  }
}

export function stepIntervalMs(speed: number): number {
  return BASE_STEP_INTERVAL_MS / speed;
}
