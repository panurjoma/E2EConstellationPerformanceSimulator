import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { INITIAL_PLAYBACK } from "../planView/playback";
import { StepControl } from "./StepControl";

function renderControl(overrides: Partial<typeof INITIAL_PLAYBACK> = {}, { stepCount = 3, timeUtc = "2026-01-01 00:00:10" } = {}) {
  const dispatch = vi.fn();
  render(<StepControl state={{ ...INITIAL_PLAYBACK, ...overrides }} stepCount={stepCount} offsetS={10} timeUtc={timeUtc} dispatch={dispatch} />);
  return dispatch;
}

describe("StepControl", () => {
  it("shows the step, offset and UTC time", () => {
    renderControl({ step: 1 });
    expect(screen.getByText("Step 2/3 · t+10 s · 2026-01-01 00:00:10 UTC")).toBeTruthy();
  });

  it("omits the time when unknown", () => {
    renderControl({}, { timeUtc: "" });
    expect(screen.getByText("Step 1/3 · t+10 s")).toBeTruthy();
  });

  it("dispatches play, step, seek and speed actions", () => {
    const dispatch = renderControl({ step: 1 });
    fireEvent.click(screen.getByLabelText("Play"));
    fireEvent.click(screen.getByLabelText("Next step"));
    fireEvent.click(screen.getByLabelText("Previous step"));
    fireEvent.change(screen.getByLabelText("Step"), { target: { value: "2" } });
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "4" } });
    expect(dispatch.mock.calls.map((call) => call[0])).toEqual([
      { type: "toggle" },
      { type: "next" },
      { type: "previous" },
      { type: "seek", step: 2 },
      { type: "speed", speed: 4 },
    ]);
  });

  it("shows pause while playing and disables buttons at the limits", () => {
    renderControl({ playing: true, step: 0 }, { stepCount: 1 });
    expect(screen.getByLabelText("Pause")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("Previous step")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("Next step")).toHaveProperty("disabled", true);
  });

  it("keeps a valid range without steps", () => {
    renderControl({}, { stepCount: 0 });
    expect(screen.getByLabelText("Step").getAttribute("max")).toBe("0");
  });
});
