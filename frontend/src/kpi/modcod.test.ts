import { describe, expect, it } from "vitest";

import { modcodLabels, modcodTraces } from "./modcod";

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
