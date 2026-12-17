import { describe, expect, it } from "vitest";

import type { JsonObject } from "../api/types";
import {
  addEntry,
  addTerminal,
  beamIds,
  defaultHopPower,
  defaultPath,
  entries,
  entryTerminals,
  findRoute,
  insertPathNode,
  moveRoute,
  newEntry,
  nextPathNode,
  pathNodeChoices,
  removeEntry,
  removePathNode,
  removeTerminal,
  replaceTerminal,
  routePath,
  setEntryField,
  setHopPower,
  setPathNode,
  setTerminalField,
  updatePath,
} from "./entries";

const SCENARIO: JsonObject = {
  carriers: [{ id: "c1" }],
  nodes: [
    { id: "sat1", kind: "satellite" },
    { id: "sat2", kind: "satellite" },
    { id: "gw1", kind: "gateway", subtype: "rf_gateway" },
    { id: "ogs1", kind: "gateway", subtype: "optical_ground_station" },
    { id: "ut1", kind: "user_terminal" },
    { id: "ut2", kind: "user_terminal" },
    { id: "ut3", kind: "user_terminal" },
  ],
};
const TIME_BASE: JsonObject = { epoch_utc: "2026-01-01T00:00:00Z", window_s: 60 };

function plan(): JsonObject {
  return {
    entries: [
      {
        carrier_id: "c1",
        terminals: [
          { terminal_id: "ut1", share: 0.5, demand_bps: 1 },
          { terminal_id: "ut2", share: 0.5, demand_bps: 1 },
        ],
        beams: [
          {
            beam_id: "b1",
            routes: [
              { terminal_id: "ut1", path: { nodes: ["gw1", "sat1", "ut1"], tx_power_w: [80, 30], interference: [{}, {}, {}] } },
              { terminal_id: "ut2", path: { nodes: ["gw1", "sat1", "ut2"], tx_power_w: [80, 30] } },
            ],
          },
        ],
      },
    ],
  };
}

const entry0 = (value: JsonObject) => entries(value)[0]!;

describe("hop power and default paths", () => {
  it("defaults power by link type", () => {
    expect(defaultHopPower(SCENARIO, { tx: "gw1", rx: "sat1" })).toBe(80);
    expect(defaultHopPower(SCENARIO, { tx: "sat1", rx: "ut1" })).toBe(30);
    expect(defaultHopPower(SCENARIO, { tx: "ut1", rx: "sat1" })).toBe(3);
    expect(defaultHopPower(SCENARIO, { tx: "sat1", rx: "sat2" })).toBe(1);
    expect(defaultHopPower(SCENARIO, { tx: "ogs1", rx: "sat1" })).toBe(1);
    expect(defaultHopPower(SCENARIO, { tx: "sat1", rx: "ogs1" })).toBe(1);
  });

  it("routes gateway → satellite → terminal, skipping missing kinds", () => {
    expect(defaultPath(SCENARIO, "ut1")).toEqual({ nodes: ["gw1", "sat1", "ut1"], tx_power_w: [80, 30] });
    expect(defaultPath({ nodes: [] }, "ut1")).toEqual({ nodes: ["ut1"], tx_power_w: [] });
  });
});

describe("entries", () => {
  it("creates an entry over the whole window", () => {
    const entry = newEntry({ scenario: SCENARIO, timeBase: TIME_BASE });
    expect(entry).toMatchObject({ carrier_id: "c1", start_utc: "2026-01-01T00:00:00Z", end_utc: "2026-01-01T00:01:00Z" });
    expect(entryTerminals(entry)).toEqual(["ut1"]);
    expect(newEntry({ scenario: { nodes: [] }, timeBase: { epoch_utc: "bad" } })).toMatchObject({ carrier_id: "c1", end_utc: "bad" });
  });

  it("adds, removes and edits entries", () => {
    const added = addEntry(plan(), { carrier_id: "c2" });
    expect(entries(added)).toHaveLength(2);
    expect(entries(removeEntry(added, 0))).toEqual([{ carrier_id: "c2" }]);
    expect(entries(setEntryField(added, 1, "carrier_id", "c3"))[1]).toEqual({ carrier_id: "c3" });
  });
});

describe("routes", () => {
  it("finds a route and its path", () => {
    expect(findRoute(entry0(plan()), "ut2")).toEqual({ beamIndex: 0, routeIndex: 1, beamId: "b1" });
    expect(findRoute(entry0(plan()), "ut9")).toBeNull();
    expect(routePath(entry0(plan()), "ut1")?.interference).toHaveLength(3);
    expect(routePath(entry0(plan()), "ut9")).toBeNull();
    expect(routePath({ beams: [{ beam_id: "b", routes: [{ terminal_id: "x", path: null }] }] }, "x")).toEqual({ nodes: [], tx_power_w: [] });
  });

  it("adds the first unassigned terminal, or a fresh id", () => {
    const added = addTerminal(plan(), 0, SCENARIO);
    expect(entryTerminals(entry0(added))).toEqual(["ut1", "ut2", "ut3"]);
    expect(findRoute(entry0(added), "ut3")?.beamId).toBe("b1");
    const fresh = addTerminal({ entries: [{ terminals: [] }] }, 0, { nodes: [] });
    expect(entry0(fresh).beams).toEqual([{ beam_id: "b1", routes: [{ terminal_id: "ut1", path: { nodes: ["ut1"], tx_power_w: [] } }] }]);
  });

  it("removes a terminal and prunes its emptied beam", () => {
    const moved = moveRoute(plan(), 0, "ut2", "b2");
    const removed = removeTerminal(moved, 0, "ut2");
    expect(entryTerminals(entry0(removed))).toEqual(["ut1"]);
    expect(beamIds(entry0(removed))).toEqual(["b1"]);
  });

  it("edits share and demand", () => {
    const edited = setTerminalField(plan(), 0, "ut2", "share", 0.25);
    expect((entry0(edited).terminals as JsonObject[])[1]).toMatchObject({ share: 0.25 });
    expect((entry0(edited).terminals as JsonObject[])[0]).toMatchObject({ share: 0.5 });
  });

  it("swaps a terminal in its assignment, route and path endpoint", () => {
    const swapped = replaceTerminal(plan(), 0, { from: "ut2", to: "ut3" });
    expect(entryTerminals(entry0(swapped))).toEqual(["ut1", "ut3"]);
    expect(routePath(entry0(swapped), "ut3")?.nodes).toEqual(["gw1", "sat1", "ut3"]);
    expect(routePath(entry0(swapped), "ut1")?.nodes).toEqual(["gw1", "sat1", "ut1"]);
    const broken = replaceTerminal({ entries: [{ beams: [{ routes: [{ terminal_id: "a", path: 1 }] }] }] }, 0, { from: "a", to: "b" });
    expect(entry0(broken).beams).toEqual([{ routes: [{ terminal_id: "b", path: { nodes: [] } }] }]);
  });

  it("moves a route to a new or existing beam", () => {
    const moved = moveRoute(plan(), 0, "ut2", "b2");
    expect(beamIds(entry0(moved))).toEqual(["b1", "b2"]);
    const back = moveRoute(moved, 0, "ut2", "b1");
    expect(beamIds(entry0(back))).toEqual(["b1"]);
    expect(findRoute(entry0(back), "ut2")?.routeIndex).toBe(1);
    const original = plan();
    expect(moveRoute(original, 0, "ut2", "")).toBe(original);
    expect(entry0(moveRoute(original, 0, "ut9", "b2"))).toBe(entry0(original));
  });
});

describe("path edits", () => {
  const path = { nodes: ["gw1", "sat1", "ut1"], tx_power_w: [80, 30], interference: [] };

  it("updates one terminal's path only", () => {
    const updated = updatePath(plan(), 0, "ut2", (draft) => ({ ...draft, tx_power_w: [1, 2] }));
    expect(routePath(entry0(updated), "ut2")?.tx_power_w).toEqual([1, 2]);
    expect(routePath(entry0(updated), "ut1")?.tx_power_w).toEqual([80, 30]);
    const split = moveRoute(plan(), 0, "ut2", "b2");
    const inOther = updatePath(split, 0, "ut2", (draft) => ({ ...draft, tx_power_w: [5, 5] }));
    expect((entry0(inOther).beams as JsonObject[])[0]).toBe((entry0(split).beams as JsonObject[])[0]);
    const original = plan();
    expect(entry0(updatePath(original, 0, "ut9", (draft) => draft))).toBe(entry0(original));
  });

  it("sets a node and keeps interference", () => {
    expect(setPathNode(path, 1, "sat2")).toEqual({ ...path, nodes: ["gw1", "sat2", "ut1"] });
  });

  it("inserts a node, copying the split hop's power and dropping interference", () => {
    expect(insertPathNode(path, 1, "sat2")).toEqual({ nodes: ["gw1", "sat1", "sat2", "ut1"], tx_power_w: [80, 30, 30] });
    expect(insertPathNode(path, 5, "sat2").tx_power_w).toEqual([80, 30, 30]);
    expect(insertPathNode({ nodes: ["ut1"], tx_power_w: [] }, 0, "sat1")).toEqual({ nodes: ["ut1", "sat1"], tx_power_w: [1] });
  });

  it("removes a node, keeping at least two", () => {
    expect(removePathNode(path, 1)).toEqual({ nodes: ["gw1", "ut1"], tx_power_w: [80] });
    expect(removePathNode(path, 2)).toEqual({ nodes: ["gw1", "sat1"], tx_power_w: [80] });
    const short = { nodes: ["gw1", "ut1"], tx_power_w: [80] };
    expect(removePathNode(short, 0)).toBe(short);
  });

  it("offers ground nodes at the ends and satellites or gateways inside", () => {
    expect(pathNodeChoices(SCENARIO, path, 0)).toEqual(["gw1", "ogs1", "ut1", "ut2", "ut3"]);
    expect(pathNodeChoices(SCENARIO, path, 1)).toEqual(["sat1", "sat2", "gw1", "ogs1"]);
    expect(pathNodeChoices(SCENARIO, { ...path, nodes: ["gw1", "ghost", "ut1"] }, 1)[0]).toBe("ghost");
    expect(pathNodeChoices(SCENARIO, path, 7)).toEqual(["sat1", "sat2", "gw1", "ogs1"]);
  });

  it("proposes an unused node, preferring satellites", () => {
    expect(nextPathNode(SCENARIO, path)).toBe("sat2");
    expect(nextPathNode({ nodes: [{ id: "a", kind: "gateway" }] }, { nodes: ["a"], tx_power_w: [] })).toBe("a");
    expect(nextPathNode({ nodes: [] }, path)).toBe("");
  });

  it("sets the power of a link on every path that shares it", () => {
    const powered = setHopPower(plan(), 0, { terminalId: "ut1", hop: 0, watts: 60 });
    expect(routePath(entry0(powered), "ut1")?.tx_power_w).toEqual([60, 30]);
    expect(routePath(entry0(powered), "ut2")?.tx_power_w).toEqual([60, 30]);
    const own = setHopPower(plan(), 0, { terminalId: "ut1", hop: 1, watts: 20 });
    expect(routePath(entry0(own), "ut2")?.tx_power_w).toEqual([80, 30]);
    const original = plan();
    expect(setHopPower(original, 0, { terminalId: "ut1", hop: 5, watts: 1 })).toBe(original);
    expect(setHopPower(original, 3, { terminalId: "ut1", hop: 0, watts: 1 })).toBe(original);
  });
});
