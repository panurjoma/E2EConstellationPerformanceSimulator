import { describe, expect, it } from "vitest";

import { modcodComparisonTraces, modcodLabels, modcodTraces } from "./modcod";
import { seriesColor } from "./palette";

const SCENARIO = {
  carriers: [{ id: "c1", modcod_table_id: "t" }, { id: "c2", modcod_table_id: "missing" }],
  modcod_tables: [{ id: "t", bits_per_symbol: [0.5, 2], required_sinr_db: [-2.4] }],
};

describe("modcodLabels", () => {
  it("labels each MODCOD of the carrier table with its bits per symbol and required SINR", () => {
    expect(modcodLabels(SCENARIO, "c1")).toEqual(["0: 0.5 b/sym @ -2.4 dB", "1: 2 b/sym"]);
  });

  it("is empty for an unknown carrier or table", () => {
    expect(modcodLabels(SCENARIO, "c2")).toEqual([]);
    expect(modcodLabels(SCENARIO, "x")).toEqual([]);
  });
});

describe("modcodTraces", () => {
  it("draws the fractions as percentages with the table labels", () => {
    expect(modcodTraces([0.25, 0.75], ["a", "b"])[0]).toMatchObject({ type: "bar", x: ["a", "b"], y: [25, 75] });
  });

  it("falls back to indices when the labels do not match", () => {
    expect(modcodTraces([1, null], ["a"])[0]).toMatchObject({ x: ["MODCOD 0", "MODCOD 1"], y: [100, null] });
  });
});

describe("modcodComparisonTraces", () => {
  it("is null when no scope has a distribution", () => {
    expect(modcodComparisonTraces([{ name: "Whole run", fractions: null, labels: [] }])).toBeNull();
  });

  it("keeps a single scope as one plain bar trace", () => {
    expect(modcodComparisonTraces([{ name: "c1", fractions: [0.5, 0.5], labels: ["a", "b"] }])).toEqual(modcodTraces([0.5, 0.5], ["a", "b"]));
  });

  it("names and colours one trace per scope, with shared labels only when every table matches", () => {
    const same = modcodComparisonTraces([
      { name: "c1", fractions: [1, 0], labels: ["a", "b"] },
      { name: "ut1", fractions: [0, 1], labels: [] },
    ]) as { name: string; x: string[]; marker: { color: string } }[];
    expect(same.map((trace) => [trace.name, trace.x, trace.marker.color])).toEqual([
      ["c1", ["a", "b"], seriesColor(0)],
      ["ut1", ["a", "b"], seriesColor(1)],
    ]);
    const mixed = modcodComparisonTraces([
      { name: "c1", fractions: [1, 0], labels: ["a", "b"] },
      { name: "c2", fractions: [0, 1], labels: ["x", "y"] },
    ]) as { x: string[] }[];
    expect(mixed[0]?.x).toEqual(["MODCOD 0", "MODCOD 1"]);
  });
});
