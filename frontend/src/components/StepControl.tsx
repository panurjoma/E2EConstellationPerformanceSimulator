import type { PlaybackAction, PlaybackState } from "../planView/playback";
import { SPEEDS } from "../planView/playback";

export interface StepControlProps {
  state: PlaybackState;
  stepCount: number;
  offsetS: number;
  timeUtc: string;
  dispatch: (action: PlaybackAction) => void;
}

export function StepControl({ state, stepCount, offsetS, timeUtc, dispatch }: StepControlProps) {
  const last = Math.max(stepCount - 1, 0);
  return (
    <div className="step-control" aria-label="Step control">
      <button type="button" onClick={() => dispatch({ type: "previous" })} disabled={state.step === 0} aria-label="Previous step">
        ◀◀
      </button>
      <button type="button" onClick={() => dispatch({ type: "toggle" })} disabled={stepCount < 2} aria-label={state.playing ? "Pause" : "Play"}>
        {state.playing ? "❚❚" : "▶"}
      </button>
      <button type="button" onClick={() => dispatch({ type: "next" })} disabled={state.step >= last} aria-label="Next step">
        ▶▶
      </button>
      <input
        type="range"
        min={0}
        max={last}
        value={state.step}
        aria-label="Step"
        onChange={(event) => dispatch({ type: "seek", step: Number(event.target.value) })}
      />
      <label>
        Speed{" "}
        <select value={state.speed} onChange={(event) => dispatch({ type: "speed", speed: Number(event.target.value) })}>
          {SPEEDS.map((speed) => (
            <option key={speed} value={speed}>
              {speed}×
            </option>
          ))}
        </select>
      </label>
      <span className="step-label">
        Step {state.step + 1}/{stepCount} · t+{offsetS.toFixed(0)} s{timeUtc ? ` · ${timeUtc} UTC` : ""}
      </span>
    </div>
  );
}
