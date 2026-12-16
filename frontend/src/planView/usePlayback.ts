import { useCallback, useEffect, useReducer } from "react";

import { INITIAL_PLAYBACK, type PlaybackAction, playbackReducer, stepIntervalMs } from "./playback";

/** Playback state over ``stepCount`` steps; while playing, the step advances every ``stepIntervalMs(speed)``. */
export function usePlayback(stepCount: number) {
  const reducer = useCallback(
    (state: typeof INITIAL_PLAYBACK, action: PlaybackAction) => playbackReducer(state, action, { stepCount }),
    [stepCount],
  );
  const [state, dispatch] = useReducer(reducer, INITIAL_PLAYBACK);

  useEffect(() => {
    if (!state.playing) {
      return undefined;
    }
    const timer = setInterval(() => dispatch({ type: "tick" }), stepIntervalMs(state.speed));
    return () => clearInterval(timer);
  }, [state.playing, state.speed]);

  return { state, dispatch };
}
