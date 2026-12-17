import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { MultiSelect } from "./MultiSelect";
import { selectionSummary, toggleValue } from "./multiSelectOptions";

const options = [
  { value: "a", label: "Alpha" },
  { value: "b", label: "Beta" },
  { value: "c", label: "Gamma" },
];

describe("selectionSummary", () => {
  it("names a single choice and counts several", () => {
    expect(selectionSummary(options, [])).toBe("none");
    expect(selectionSummary(options, ["b"])).toBe("Beta");
    expect(selectionSummary(options, ["a", "c", "gone"])).toBe("2 of 3 selected");
  });
});

describe("toggleValue", () => {
  it("adds and removes a value in option order", () => {
    expect(toggleValue(options, ["c"], "a")).toEqual(["a", "c"]);
    expect(toggleValue(options, ["a", "c"], "a")).toEqual(["c"]);
  });
});

describe("MultiSelect", () => {
  it("lists the options as checkboxes and reports the toggled selection", () => {
    const onChange = vi.fn();
    render(<MultiSelect label="Pick" options={options} selected={["a"]} onChange={onChange} />);
    expect(screen.getByText("Pick: Alpha")).toBeTruthy();
    const boxes = screen.getAllByRole("checkbox") as HTMLInputElement[];
    expect(boxes.map((box) => box.checked)).toEqual([true, false, false]);
    fireEvent.click(boxes[2]!);
    expect(onChange).toHaveBeenCalledWith(["a", "c"]);
  });
});
