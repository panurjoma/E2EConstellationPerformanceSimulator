import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { VALID_REPORT, violation } from "../test/fixtures";
import { ValidationPanel } from "./ValidationPanel";

describe("ValidationPanel", () => {
  it("shows a valid plan with its flags", () => {
    render(<ValidationPanel report={VALID_REPORT} />);
    expect(screen.getByText("Plan valid · 0 rejections · 1 flag")).toBeTruthy();
    expect(screen.getByLabelText("Flags").textContent).toContain("power_budget");
    expect(screen.queryByLabelText("Rejections")).toBeNull();
  });

  it("shows a rejected plan with its rejections", () => {
    render(<ValidationPanel report={{ valid: false, violations: [violation({})], counts: { unknown_node: 1 } }} />);
    expect(screen.getByText("Plan rejected · 1 rejection · 0 flags")).toBeTruthy();
    expect(screen.getByLabelText("Rejections").textContent).toContain("unknown_node");
    expect(screen.queryByLabelText("Flags")).toBeNull();
  });
});
