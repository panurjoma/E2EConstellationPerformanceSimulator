import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { EXAMPLES_DIR } from "../test/fixtures";
import { carrierIds, planEntries, scenarioCarriers } from "./carriers";

const scenario = JSON.parse(readFileSync(resolve(EXAMPLES_DIR, "basic", "scenario.json"), "utf8")) as Record<string, unknown>;
const plan = JSON.parse(readFileSync(resolve(EXAMPLES_DIR, "basic", "plan.json"), "utf8")) as Record<string, unknown>;

describe("scenarioCarriers", () => {
  it("reads the carrier configuration of the golden scenario", () => {
    const [c1] = scenarioCarriers(scenario);
    expect(c1).toMatchObject({ id: "c1", modcodTableId: expect.any(String) });
    expect(c1?.bandwidthHz).toBeGreaterThan(0);
  });

  it("tolerates missing or malformed fields", () => {
    expect(scenarioCarriers({ carriers: [{ bandwidth_hz: "wide" }, 3] })).toEqual([
      { id: "?", centerFrequencyHz: null, bandwidthHz: null, rolloff: null, modcodTableId: null, implementationLossDb: 0 },
    ]);
    expect(scenarioCarriers({})).toEqual([]);
  });
});

describe("planEntries", () => {
  it("summarises the golden plan entries with their default interference mode", () => {
    const entries = planEntries(plan);
    expect(entries[0]).toMatchObject({ entryIndex: 0, carrierId: "c1", interferenceMode: "delta_only", beamIds: ["b1"] });
    expect(entries[0]?.terminals[0]).toEqual({ terminalId: "ut1", share: 0.6, demandBps: 3e8 });
  });

  it("tolerates missing fields", () => {
    expect(planEntries({ entries: [{ beams: [{}], terminals: [{}] }] })).toEqual([
      { entryIndex: 0, carrierId: "?", startUtc: "", endUtc: "", interferenceMode: "delta_only", beamIds: ["?"], terminals: [{ terminalId: "?", share: null, demandBps: null }] },
    ]);
  });
});

describe("carrierIds", () => {
  it("lists scenario carriers first, then unknown plan carriers, once each", () => {
    expect(carrierIds({ scenario: { carriers: [{ id: "c1" }, { id: "c2" }] }, plan: { entries: [{ carrier_id: "c9" }, { carrier_id: "c1" }] } })).toEqual([
      "c1",
      "c2",
      "c9",
    ]);
  });
});
