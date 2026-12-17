import { describe, expect, it } from "vitest";

import { addCarrier, carriers, modcodTableIds, removeCarrier, renameCarrier } from "./carriers";

const SCENARIO = { carriers: [{ id: "c1", bandwidth_hz: 1 }], modcod_tables: [{ id: "t1" }] };
const PLAN = { entries: [{ carrier_id: "c1" }, { carrier_id: "c2" }] };

describe("carrier helpers", () => {
  it("adds a copy of the last carrier with a new id, or a default", () => {
    expect(carriers(addCarrier(SCENARIO))[1]).toEqual({ id: "c2", bandwidth_hz: 1 });
    expect(carriers(addCarrier({ modcod_tables: [{ id: "t1" }] }))[0]).toMatchObject({ id: "c1", modcod_table_id: "t1" });
    expect(carriers(addCarrier({}))[0]).toMatchObject({ modcod_table_id: "dvbs2x" });
  });

  it("removes a carrier", () => {
    expect(carriers(removeCarrier(SCENARIO, 0))).toEqual([]);
  });

  it("renames a carrier and its plan entries", () => {
    const renamed = renameCarrier({ scenario: SCENARIO, plan: PLAN }, { from: "c1", to: "k1" });
    expect(carriers(renamed.scenario)[0]!.id).toBe("k1");
    expect(renamed.plan.entries).toEqual([{ carrier_id: "k1" }, { carrier_id: "c2" }]);
    const study = { scenario: SCENARIO, plan: PLAN };
    expect(renameCarrier(study, { from: "c1", to: "" })).toEqual(study);
    expect(renameCarrier(study, { from: "c1", to: "c1" })).toEqual(study);
  });

  it("lists the MODCOD table ids", () => {
    expect(modcodTableIds(SCENARIO)).toEqual(["t1"]);
  });
});
