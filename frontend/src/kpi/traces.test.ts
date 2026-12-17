import { describe, expect, it } from "vitest";

import { RUN_RESULT } from "../test/fixtures";
import { RUN_SCOPE, scopeRates, scopeTerminals } from "./scope";
import { seriesColor } from "./palette";
import { REASON_COLORS, rateTraces, rowChartHeight, scopeRateTraces, servingTraces, stepMarker, terminalName, terminalTraces, timeLayout } from "./traces";

const { series } = RUN_RESULT;
const offsets = series.offsets_s;
const terminals = scopeTerminals(series, RUN_SCOPE);

describe("stepMarker and timeLayout", () => {
  it("marks the step offset across the full chart height", () => {
    expect(stepMarker(10)).toMatchObject({ type: "line", x0: 10, x1: 10, yref: "paper", y0: 0, y1: 1 });
  });

  it("titles the chart and adds the marker only when a step is set", () => {
    const layout = timeLayout({ title: "T", yTitle: "Y", markerOffsetS: 20 });
    expect(layout.title).toEqual({ text: "T" });
    expect(layout.yaxis?.title).toEqual({ text: "Y" });
    expect(layout.shapes).toEqual([stepMarker(20)]);
    expect(timeLayout({ title: "T", yTitle: "Y", markerOffsetS: null }).shapes).toEqual([]);
  });
});

describe("rowChartHeight", () => {
  it("grows with the number of rows", () => {
    expect(rowChartHeight(0)).toBe(140);
    expect(rowChartHeight(4)).toBe(244);
  });
});

describe("rateTraces", () => {
  it("draws throughput, goodput and demand in Mbps", () => {
    const traces = rateTraces(offsets, scopeRates(series, RUN_SCOPE));
    expect(traces.map((trace) => trace.name)).toEqual(["Throughput", "Goodput", "Demand"]);
    expect(traces[0]).toMatchObject({ x: offsets, y: [200, 150, 50] });
    expect(traces[2]).toMatchObject({ y: [200, 300, 0] });
  });
});

describe("scopeRateTraces", () => {
  it("keeps the plain lines for one scope", () => {
    const rates = scopeRates(series, RUN_SCOPE);
    expect(scopeRateTraces(offsets, [{ label: "Whole run", rates }])).toEqual(rateTraces(offsets, rates));
  });

  it("overlays the throughput, goodput and demand of each scope in its colour", () => {
    const traces = scopeRateTraces(offsets, [
      { label: "c1", rates: scopeRates(series, { kind: "carrier", carrierId: "c1" }) },
      { label: "c2", rates: scopeRates(series, { kind: "carrier", carrierId: "c2" }) },
    ]) as { name: string; y: unknown; line: { color: string; dash?: string } }[];
    expect(traces.map((trace) => trace.name)).toEqual(["c1 throughput", "c1 goodput", "c1 demand", "c2 throughput", "c2 goodput", "c2 demand"]);
    expect(traces[0]).toMatchObject({ y: [200, 100, null], line: { color: seriesColor(0) } });
    expect(traces[3]).toMatchObject({ y: [null, 50, 50], line: { color: seriesColor(1) } });
    expect(traces[2]?.line.dash).toBe("dash");
  });
});

describe("terminalTraces", () => {
  it("draws one line per terminal, only at scheduled steps", () => {
    const traces = terminalTraces(offsets, terminals, "sinr_db");
    expect(traces.map((trace) => trace.name)).toEqual(["ut1 (c1)", "ut2 (c1)", "ut2 (c2)"]);
    expect(traces[0]).toMatchObject({ y: [12, -1, null] });
    expect(traces[2]).toMatchObject({ y: [null, -1, null] });
  });

  it("shows the delay in milliseconds", () => {
    expect(terminalTraces(offsets, terminals.slice(0, 1), "delay_s")[0]).toMatchObject({ y: [12, null, null] });
  });

  it("names a terminal with its carrier", () => {
    expect(terminalName(terminals[0]!)).toBe("ut1 (c1)");
  });
});

describe("servingTraces", () => {
  it("draws one marker trace per reason", () => {
    const traces = servingTraces(offsets, terminals);
    expect(traces.map((trace) => trace.name)).toEqual(["OK", "LOW_SINR", "NOT_SCHEDULED"]);
    expect(traces[0]).toMatchObject({
      x: [0, 0, 10, 0],
      y: ["ut1 (c1)", "ut2 (c1)", "ut2 (c1)", "ut2 (c2)"],
      marker: { color: REASON_COLORS.OK },
    });
    expect(traces[1]).toMatchObject({ y: ["ut1 (c1)", "ut2 (c2)"], marker: { color: "#e4572e" } });
    expect(traces[0]).not.toHaveProperty("text");
  });
});
