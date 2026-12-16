import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StudyLoader } from "./StudyLoader";

describe("StudyLoader", () => {
  it("shows the loaded file names and passes picked files on", () => {
    const onFile = vi.fn();
    render(<StudyLoader parts={{ plan: { name: "plan.json", value: {} } }} onFile={onFile} onExample={vi.fn()} />);
    expect(screen.getByText("plan.json")).toBeTruthy();
    expect(screen.getAllByText("not loaded")).toHaveLength(2);
    const file = new File(["{}"], "scenario.json");
    fireEvent.change(screen.getByLabelText("Scenario JSON"), { target: { files: [file] } });
    expect(onFile).toHaveBeenCalledWith("scenario", file);
  });

  it("ignores an empty pick", () => {
    const onFile = vi.fn();
    render(<StudyLoader parts={{}} onFile={onFile} onExample={vi.fn()} />);
    fireEvent.change(screen.getByLabelText("Plan JSON"), { target: { files: [] } });
    expect(onFile).not.toHaveBeenCalled();
  });

  it("loads the selected example, the constellation by default", () => {
    const onExample = vi.fn();
    render(<StudyLoader parts={{}} onFile={vi.fn()} onExample={onExample} />);
    fireEvent.click(screen.getByText("Load example"));
    fireEvent.change(screen.getByLabelText("Example"), { target: { value: "basic" } });
    fireEvent.click(screen.getByText("Load example"));
    expect(onExample.mock.calls).toEqual([["constellation"], ["basic"]]);
  });
});
