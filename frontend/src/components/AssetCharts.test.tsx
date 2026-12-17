import { fireEvent, render, screen } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { RUN_RESULT } from "../test/fixtures";
import { AssetCharts } from "./AssetCharts";

const assets = RUN_RESULT.kpis.assets!;

function lastData(label: string) {
  const element = screen.getByRole("img", { name: label });
  const calls = vi.mocked(Plotly.react).mock.calls.filter((call) => call[0] === element);
  return calls[calls.length - 1]?.[1] as { x?: unknown; y?: unknown; name?: string }[];
}

describe("AssetCharts", () => {
  it("shows the power interfaces, busiest first, and the busiest one in detail", () => {
    render(<AssetCharts assets={assets} series={RUN_RESULT.series} markerOffsetS={0} />);
    expect(screen.getByText("2 loaded interfaces · dashed line: capacity")).toBeTruthy();
    expect(lastData("Utilisation bars")[0]?.x).toEqual(["gw1 feeder tx", "sat1 user tx"]);
    expect(lastData("Utilisation heatmap")[0]?.y).toEqual(["gw1 feeder tx", "sat1 user tx"]);
    expect(lastData("Interface use")[0]?.y).toEqual([400, 600, 100]);
    expect(screen.getByLabelText("Interface summary").textContent).toBe("gw1 feeder tx: 500 W · peak 120.0 % · over capacity 0.0 % of steps");
  });

  it("overlays the selected interfaces in detail", () => {
    render(<AssetCharts assets={assets} series={RUN_RESULT.series} markerOffsetS={0} />);
    fireEvent.click(screen.getByRole("checkbox", { name: "sat1 user tx" }));
    expect(lastData("Interface use").map((trace) => trace.y)).toEqual([[400, 600, 100], expect.anything(), [160, 80, null], expect.anything()]);
    expect(screen.getByLabelText("Interface summary").children).toHaveLength(2);
    fireEvent.click(screen.getByRole("checkbox", { name: "gw1 feeder tx" }));
    expect(lastData("Interface use")[0]?.y).toEqual([160, 80, null]);
  });

  it("switches resource and reports a resource that no interface uses", () => {
    render(<AssetCharts assets={assets} series={RUN_RESULT.series} markerOffsetS={null} />);
    fireEvent.change(screen.getByLabelText("Resource"), { target: { value: "bandwidth" } });
    expect(screen.getByLabelText("Interface summary").textContent).toMatch(/^gw1 feeder tx: no capacity limit/);
    expect(screen.getByText(/used MHz shown/)).toBeTruthy();
    expect(lastData("Interface use").map((trace) => trace.name)).toEqual(["gw1 feeder tx used"]);
    expect(lastData("Utilisation bars")[0]?.y).not.toEqual([null]);
    fireEvent.change(screen.getByLabelText("Resource"), { target: { value: "throughput" } });
    expect(screen.getByText("No interface uses throughput in this run.")).toBeTruthy();
  });
});
