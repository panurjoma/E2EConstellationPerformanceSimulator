import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import type { JsonObject } from "../api/types";
import { inferWalker, replaceSatellites, satelliteId, walkerElements, walkerIssue, walkerSatellites, type WalkerParams, wrapDegrees } from "./walker";

const PARAMS: WalkerParams = { planes: 4, perPlane: 6, altitudeM: 1_050_000, inclinationDeg: 89, raanStartDeg: 55.6608, raanSpreadDeg: 120, phasing: 1 };
const EXAMPLE = JSON.parse(readFileSync(resolve(__dirname, "../../public/examples/constellation/scenario.json"), "utf8")) as JsonObject;

describe("walker", () => {
  it("wraps angles into [0, 360)", () => {
    expect(wrapDegrees(370)).toBe(10);
    expect(wrapDegrees(-30)).toBe(330);
    expect(wrapDegrees(359.9999999999999)).toBe(0);
  });

  it("spreads planes over the RAAN spread and phases planes by F", () => {
    const elements = walkerElements(PARAMS);
    expect(elements).toHaveLength(24);
    expect(elements[1]).toEqual({ plane: 0, index: 1, raanDeg: 55.6608, argLatitudeDeg: 60 });
    expect(elements[6]).toEqual({ plane: 1, index: 0, raanDeg: 85.6608, argLatitudeDeg: 15 });
  });

  it("names satellites by plane and index, padded past 9", () => {
    expect(satelliteId({ plane: 1, index: 2, planes: 4, perPlane: 6 })).toBe("sat23");
    expect(satelliteId({ plane: 1, index: 2, planes: 12, perPlane: 6 })).toBe("sat02_03");
  });

  it("copies the template payload into every generated satellite", () => {
    const satellites = walkerSatellites({ ...PARAMS, planes: 2, perPlane: 2 }, { payload: "regenerative", optical_terminal: { count: 4 } });
    expect(satellites.map((satellite) => satellite.id)).toEqual(["sat11", "sat12", "sat21", "sat22"]);
    expect(satellites[3]).toMatchObject({ kind: "satellite", payload: "regenerative", orbit: { altitude_m: 1_050_000, arg_latitude_deg: 270 } });
    expect(satellites[0]!.optical_terminal).not.toBe(satellites[1]!.optical_terminal);
  });

  it("replaces the satellites and keeps the ground nodes", () => {
    const scenario = { nodes: [{ id: "old", kind: "satellite" }, { id: "gw", kind: "gateway" }] };
    expect(replaceSatellites(scenario, [{ id: "new", kind: "satellite" }]).nodes).toEqual([
      { id: "new", kind: "satellite" },
      { id: "gw", kind: "gateway" },
    ]);
  });

  it("infers the example pattern, and the generator reproduces its orbits", () => {
    const params = inferWalker(EXAMPLE);
    expect(params).toEqual({ ...PARAMS, raanStartDeg: 55.6608 });
    const generated = walkerSatellites(params, {});
    const original = (EXAMPLE.nodes as JsonObject[]).filter((node) => node.kind === "satellite");
    expect(generated.map((satellite) => satellite.id)).toEqual(original.map((node) => node.id));
    generated.forEach((satellite, index) => {
      const orbit = original[index]!.orbit as Record<string, number>;
      for (const [key, value] of Object.entries(satellite.orbit as Record<string, number>)) {
        expect(value).toBeCloseTo(orbit[key]!, 6);
      }
    });
  });

  it("defaults without satellites and handles a single plane", () => {
    expect(inferWalker({ nodes: [] }).planes).toBe(4);
    const single = inferWalker({ nodes: [{ kind: "satellite", orbit: { altitude_m: 5e5, inclination_deg: 53, raan_deg: 10, arg_latitude_deg: 0 } }] });
    expect(single).toMatchObject({ planes: 1, perPlane: 1, raanSpreadDeg: 180, phasing: 0, altitudeM: 5e5 });
  });

  it("explains invalid patterns", () => {
    expect(walkerIssue(PARAMS)).toBeNull();
    expect(walkerIssue({ ...PARAMS, planes: 0 })).toMatch(/whole numbers/);
    expect(walkerIssue({ ...PARAMS, perPlane: 2.5 })).toMatch(/whole numbers/);
    expect(walkerIssue({ ...PARAMS, planes: 100, perPlane: 100 })).toMatch(/at most/);
    expect(walkerIssue({ ...PARAMS, altitudeM: 0 })).toMatch(/altitude/);
    expect(walkerIssue({ ...PARAMS, inclinationDeg: 200 })).toMatch(/altitude/);
    expect(walkerIssue({ ...PARAMS, phasing: 4 })).toMatch(/phasing/);
  });
});
