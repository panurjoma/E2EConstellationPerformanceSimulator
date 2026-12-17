import { describe, expect, it } from "vitest";

import type { JsonObject } from "../api/types";
import {
  copyPayloadToSatellites,
  defaultRfAntenna,
  newGateway,
  newTerminal,
  nodeIds,
  nodeIndex,
  removeNode,
  renameNode,
  renameNodeInPlan,
  withGatewaySubtype,
  withSatelliteInterface,
  withTerminalSubtype,
} from "./nodes";

const SCENARIO: JsonObject = {
  nodes: [
    { id: "sat1", kind: "satellite", orbit: { raan_deg: 0 }, payload: "transparent", user_antenna: { band: "Ka" } },
    { id: "sat2", kind: "satellite", orbit: { raan_deg: 30 }, payload: "regenerative" },
    { id: "gw1", kind: "gateway", subtype: "rf_gateway", rf_antenna: { band: "Ka" } },
    { id: "ut1", kind: "user_terminal", subtype: "fixed_dish", antenna: { antenna_type: "dish", band: "Ku" } },
  ],
};

const PLAN: JsonObject = {
  entries: [
    {
      terminals: [{ terminal_id: "ut1" }],
      beams: [{ beam_id: "b1", routes: [{ terminal_id: "ut1", path: { nodes: ["gw1", "sat1", "ut1"] } }, { terminal_id: "ut2", path: "bad" }] }],
    },
  ],
};

describe("node helpers", () => {
  it("lists ids by kind and finds a node", () => {
    expect(nodeIds(SCENARIO, "satellite")).toEqual(["sat1", "sat2"]);
    expect(nodeIds(SCENARIO)).toHaveLength(4);
    expect(nodeIndex(SCENARIO, "gw1")).toBe(2);
    expect(nodeIndex(SCENARIO, "none")).toBe(-1);
  });

  it("gives a default RF antenna per role", () => {
    expect(defaultRfAntenna("feeder").antenna_type).toBe("dish");
    expect(defaultRfAntenna("dish_terminal").power_budget_w).toBe(4);
    expect(defaultRfAntenna("phased_terminal").antenna_type).toBe("phased_array");
    expect(defaultRfAntenna("user_beam").max_scan_deg).toBe(62);
  });

  it("creates gateways and terminals with free ids and matching interfaces", () => {
    expect(newGateway("rf_gateway", ["gw1"])).toMatchObject({ id: "gw2", rf_antenna: { antenna_type: "dish" } });
    expect(newGateway("optical_ground_station", [])).toMatchObject({ id: "ogs1", optical_terminal: { max_range_m: 3.2e6 } });
    expect(newTerminal("fixed_dish", ["ut1"])).toMatchObject({ id: "ut2", antenna: { antenna_type: "dish" } });
    expect(newTerminal("fixed_dish", []).motion).toBeUndefined();
    expect(newTerminal("maritime_mobile", [])).toMatchObject({ antenna: { antenna_type: "phased_array" }, motion: { speed_mps: 10 } });
  });

  it("switches a gateway subtype and its interface", () => {
    const rf = SCENARIO.nodes ? (SCENARIO.nodes as JsonObject[])[2]! : {};
    const optical = withGatewaySubtype(rf, "optical_ground_station");
    expect(optical.rf_antenna).toBeUndefined();
    expect(optical.optical_terminal).toMatchObject({ wavelength_nm: 1550 });
    const back = withGatewaySubtype({ ...optical, rf_antenna: null }, "rf_gateway");
    expect(back).toMatchObject({ subtype: "rf_gateway", rf_antenna: { antenna_type: "dish" } });
    expect(back.optical_terminal).toBeUndefined();
    expect(withGatewaySubtype(rf, "rf_gateway").rf_antenna).toEqual({ band: "Ka" });
  });

  it("switches a terminal subtype, its antenna type and motion", () => {
    const dish = (SCENARIO.nodes as JsonObject[])[3]!;
    expect(withTerminalSubtype(dish, "fixed_dish").antenna).toEqual({ antenna_type: "dish", band: "Ku" });
    const phased = withTerminalSubtype(dish, "fixed_phased_array");
    expect(phased.antenna).toMatchObject({ antenna_type: "phased_array", band: "Ku" });
    const mobile = withTerminalSubtype(dish, "maritime_mobile");
    expect(mobile.antenna).toEqual({ antenna_type: "dish", band: "Ku" });
    expect(mobile.motion).toEqual({ speed_mps: 10, heading_deg: 0 });
    expect(withTerminalSubtype({ ...mobile, motion: { speed_mps: 3 } }, "maritime_mobile").motion).toEqual({ speed_mps: 3 });
    expect(withTerminalSubtype(mobile, "fixed_dish").motion).toBeUndefined();
    expect(withTerminalSubtype({ id: "x" }, "fixed_dish").antenna).toMatchObject({ antenna_type: "dish", band: "Ka" });
  });

  it("adds and removes satellite interfaces", () => {
    const satellite = (SCENARIO.nodes as JsonObject[])[0]!;
    expect(withSatelliteInterface(satellite, "user_antenna", true)).toBe(satellite);
    expect(withSatelliteInterface(satellite, "user_antenna", false).user_antenna).toBeUndefined();
    expect(withSatelliteInterface(satellite, "feeder_antenna", true).feeder_antenna).toMatchObject({ antenna_type: "dish" });
    expect(withSatelliteInterface(satellite, "optical_terminal", true).optical_terminal).toMatchObject({ count: 4 });
    expect(withSatelliteInterface(satellite, "user_antenna", true)).toBe(satellite);
  });

  it("copies one satellite's payload to the others, keeping ids and orbits", () => {
    const copied = copyPayloadToSatellites(SCENARIO, "sat1").nodes as JsonObject[];
    expect(copied[1]).toEqual({ id: "sat2", kind: "satellite", orbit: { raan_deg: 30 }, payload: "transparent", user_antenna: { band: "Ka" } });
    expect(copied[2]).toBe((SCENARIO.nodes as JsonObject[])[2]);
    expect(copyPayloadToSatellites(SCENARIO, "gw1")).toBe(SCENARIO);
  });

  it("renames a node in the scenario and every plan reference", () => {
    const renamed = renameNode({ scenario: SCENARIO, plan: PLAN }, { from: "ut1", to: "ut9" });
    expect(nodeIds(renamed.scenario)).toContain("ut9");
    const entry = (renamed.plan.entries as JsonObject[])[0]!;
    expect(entry.terminals).toEqual([{ terminal_id: "ut9" }]);
    const routes = ((entry.beams as JsonObject[])[0]!.routes as JsonObject[])!;
    expect(routes[0]).toEqual({ terminal_id: "ut9", path: { nodes: ["gw1", "sat1", "ut9"] } });
    expect(routes[1]).toEqual({ terminal_id: "ut2", path: "bad" });
    expect(renameNodeInPlan({ entries: [{ beams: [{ routes: [{ path: {} }] }] }] }, "a", "b")).toEqual({
      entries: [{ terminals: [], beams: [{ routes: [{ terminal_id: undefined, path: { nodes: [] } }] }] }],
    });
  });

  it("keeps the study when the new id is empty, unchanged or taken", () => {
    const study = { scenario: SCENARIO, plan: PLAN };
    expect(renameNode(study, { from: "ut1", to: "" })).toEqual(study);
    expect(renameNode(study, { from: "ut1", to: "ut1" })).toEqual(study);
    expect(renameNode(study, { from: "ut1", to: "gw1" })).toEqual(study);
  });

  it("removes a node", () => {
    expect(nodeIds(removeNode(SCENARIO, "sat2"))).toEqual(["sat1", "gw1", "ut1"]);
  });
});
