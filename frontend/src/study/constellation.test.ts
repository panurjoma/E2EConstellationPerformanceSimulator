import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { EXAMPLES_DIR } from "../test/fixtures";
import { orbitalPlanes, satelliteSummary } from "./constellation";

const satellite = (id: string, raan: number | undefined, argLat: number) => ({
  id,
  kind: "satellite",
  payload: "transparent",
  orbit: { altitude_m: 1.05e6, inclination_deg: 89, raan_deg: raan, arg_latitude_deg: argLat },
});

describe("satelliteSummary", () => {
  it("reads the orbit elements, payload and interfaces", () => {
    const summary = satelliteSummary({
      ...satellite("s1", 10, 30),
      user_antenna: { band: "Ka", antenna_type: "phased_array" },
      feeder_antenna: { antenna_type: "parabolic" },
      optical_terminal: { wavelength_nm: 1550 },
    });
    expect(summary).toEqual({
      id: "s1",
      altitudeM: 1.05e6,
      inclinationDeg: 89,
      raanDeg: 10,
      argLatitudeDeg: 30,
      payload: "transparent",
      interfaces: ["user Ka phased_array", "feeder ? parabolic", "optical 1550 nm"],
    });
  });

  it("tolerates missing fields", () => {
    expect(satelliteSummary({ optical_terminal: {}, user_antenna: "bad" })).toEqual({
      id: "?",
      altitudeM: null,
      inclinationDeg: null,
      raanDeg: null,
      argLatitudeDeg: null,
      payload: "—",
      interfaces: ["optical"],
    });
  });
});

describe("orbitalPlanes", () => {
  it("groups satellites by RAAN, sorting planes and slots, satellites without RAAN last", () => {
    const planes = orbitalPlanes({
      nodes: [satellite("b2", 20, 90), satellite("a1", 10.001, 0), satellite("b1", 20, 30), satellite("x", undefined, 0), { id: "gw", kind: "gateway" }],
    });
    expect(planes.map((plane) => [plane.raanDeg, plane.satellites.map((item) => item.id)])).toEqual([
      [10, ["a1"]],
      [20, ["b1", "b2"]],
      [null, ["x"]],
    ]);
    expect(planes[1]?.inclinationDeg).toBe(89);
  });

  it("is empty without satellites", () => {
    expect(orbitalPlanes({})).toEqual([]);
  });

  it("finds the 4 planes of 6 satellites of the constellation example", () => {
    const scenario = JSON.parse(readFileSync(resolve(EXAMPLES_DIR, "constellation", "scenario.json"), "utf8"));
    const planes = orbitalPlanes(scenario);
    expect(planes.map((plane) => plane.satellites.length)).toEqual([6, 6, 6, 6]);
  });
});
