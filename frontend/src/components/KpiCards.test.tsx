import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { kpiRecord } from "../test/fixtures";
import { KpiCards } from "./KpiCards";

describe("KpiCards", () => {
  it("shows the cards of each group with their value and detail", () => {
    render(<KpiCards record={kpiRecord()} title="Whole run" />);
    expect(screen.getByRole("heading", { name: "Whole run" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Latency" })).toBeTruthy();
    const card = screen.getByLabelText("Throughput (mean)");
    expect(within(card).getByText("150.0 Mbps")).toBeTruthy();
    expect(within(card).getByText(/^p5 \/ p50 \/ p95/)).toBeTruthy();
    expect(within(screen.getByLabelText("Spectral efficiency")).queryByText(/./, { selector: ".kpi-detail" })).toBeNull();
  });
});
