import { describe, expect, it } from "vitest";

import { assetRecord, RUN_RESULT } from "../test/fixtures";
import {
  capacityText,
  heatmapLayout,
  interfaceKey,
  interfaceLabel,
  interfaceTraces,
  usedInterfaces,
  utilisationBars,
  utilisationHeatmap,
  utilisationLayout,
} from "./assets";

const records = RUN_RESULT.kpis.assets!.interfaces;
const series = RUN_RESULT.series.assets;
const offsets = RUN_RESULT.series.offsets_s;

describe("interface keys and labels", () => {
  it("matches a summary record to its step series", () => {
    expect(interfaceKey(records[0]!)).toBe(interfaceKey(series[0]!));
    expect(interfaceKey(records[0]!)).toBe("satellite|sat1|user|tx|power");
  });

  it("labels by node, port and direction, falling back to the kind", () => {
    expect(interfaceLabel(records[0]!)).toBe("sat1 user tx");
    expect(interfaceLabel(assetRecord({ node_id: null, port: null }))).toBe("satellite tx");
  });
});

describe("usedInterfaces", () => {
  it("keeps loaded interfaces of the resource, busiest first", () => {
    expect(usedInterfaces(records, "power").map(interfaceLabel)).toEqual(["gw1 feeder tx", "sat1 user tx"]);
    expect(usedInterfaces(records, "bandwidth")).toHaveLength(1);
    expect(usedInterfaces(records, "throughput")).toEqual([]);
  });

  it("orders equal utilisation by peak use", () => {
    const a = assetRecord({ node_id: "a", used_peak: 1, utilisation_peak: null });
    const b = assetRecord({ node_id: "b", used_peak: 2, utilisation_peak: null });
    expect(usedInterfaces([a, b], "power").map((item) => item.node_id)).toEqual(["b", "a"]);
  });
});

describe("utilisationBars and layout", () => {
  it("draws mean and peak utilisation in percent", () => {
    const [mean, peak] = utilisationBars(usedInterfaces(records, "power"));
    expect(mean).toMatchObject({ name: "Mean", x: ["gw1 feeder tx", "sat1 user tx"], y: [60, 50] });
    expect(peak).toMatchObject({ name: "Peak", y: [120, 80] });
    expect(utilisationBars([records[1]!])[0]).toMatchObject({ y: [null] });
  });

  it("marks the capacity limit at 100 %", () => {
    const layout = utilisationLayout("power");
    expect(layout.title).toEqual({ text: "Interface power utilisation" });
    expect(layout.shapes?.[0]).toMatchObject({ y0: 100, y1: 100 });
  });
});

describe("utilisationHeatmap", () => {
  it("has one row per requested interface with a capacity, in percent per step", () => {
    const keys = [interfaceKey(series[2]!), interfaceKey(series[1]!), interfaceKey(series[0]!), "missing"];
    expect(utilisationHeatmap(series, keys, offsets)[0]).toMatchObject({
      type: "heatmap",
      x: offsets,
      y: ["gw1 feeder tx", "sat1 user tx"],
      z: [
        [80, 120, 20],
        [80, 40, null],
      ],
    });
  });
});

describe("heatmapLayout", () => {
  it("lists the rows top-down and keeps the rest of the layout", () => {
    const layout = heatmapLayout({ title: { text: "T" }, yaxis: { automargin: true } });
    expect(layout).toEqual({ title: { text: "T" }, yaxis: { automargin: true, autorange: "reversed" } });
  });
});

describe("interfaceTraces", () => {
  it("draws the use and the capacity line", () => {
    const traces = interfaceTraces(series[0]!, offsets);
    expect(traces.map((trace) => trace.name)).toEqual(["Used (W)", "Capacity"]);
    expect(traces[1]).toMatchObject({ y: [200, 200, 200] });
  });

  it("has no capacity line without a capacity", () => {
    expect(interfaceTraces(series[1]!, offsets).map((trace) => trace.name)).toEqual(["Used (Hz)"]);
  });
});

describe("capacityText", () => {
  it("shows the capacity in the resource unit", () => {
    expect(capacityText(records[0]!)).toBe("200 W");
    expect(capacityText(records[3]!)).toBe("10.00 Gbps");
    expect(capacityText(records[1]!)).toBe("no capacity limit");
  });
});
