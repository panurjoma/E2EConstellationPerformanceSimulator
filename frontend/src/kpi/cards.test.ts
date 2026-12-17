import { describe, expect, it } from "vitest";

import { kpiRecord } from "../test/fixtures";
import { comparisonRows, KPI_GROUPS, kpiCards, percentileSummary } from "./cards";
import { formatDb } from "./format";

describe("percentileSummary", () => {
  it("lists the percentile keys then their values", () => {
    expect(percentileSummary({ p5: 1, p95: null }, formatDb)).toBe("p5 / p95: 1.0 dB / —");
    expect(percentileSummary({}, formatDb)).toBe("");
  });
});

describe("kpiCards", () => {
  it("formats the headline KPIs of a record in the dashboard groups", () => {
    const cards = kpiCards(kpiRecord({ mtbo_s: null }));
    const byLabel = (label: string) => cards.find((card) => card.label === label);
    expect(byLabel("Availability")?.value).toBe("100.0 %");
    expect(byLabel("Throughput (mean)")).toMatchObject({ value: "150.0 Mbps", detail: "p5 / p50 / p95: 100.0 Mbps / 150.0 Mbps / 200.0 Mbps" });
    expect(byLabel("SINR")?.value).toBe("12.0 dB");
    expect(byLabel("Delay (mean)")?.value).toBe("12.0 ms");
    expect(byLabel("MTBO")?.value).toBe("—");
    expect(byLabel("Path switches")).toBeUndefined();
    expect(byLabel("Airtime utilisation (mean)")?.detail).toBe("peak 80.0 %");
    expect(new Set(cards.map((card) => card.group))).toEqual(new Set(KPI_GROUPS));
  });

  it("asks for a carrier when the airtime utilisation is undefined", () => {
    const card = kpiCards(kpiRecord({ utilisation_mean: null })).find((item) => item.label === "Airtime utilisation (mean)");
    expect(card).toMatchObject({ value: "—", detail: "per carrier: select a carrier" });
  });
});

describe("comparisonRows", () => {
  it("lists each KPI once with one value per record", () => {
    const rows = comparisonRows([kpiRecord(), kpiRecord({ available_fraction: 0.5 })]);
    expect(rows.find((row) => row.label === "Availability")).toEqual({ group: "Service", label: "Availability", values: ["100.0 %", "50.0 %"] });
    expect(rows).toHaveLength(kpiCards(kpiRecord()).length);
    expect(comparisonRows([])).toEqual([]);
  });
});
