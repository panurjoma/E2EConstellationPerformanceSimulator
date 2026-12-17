import { describe, expect, it } from "vitest";

import { ISL_VIEW, PLAN_VIEW } from "../test/fixtures";
import { EARTH_RADIUS_KM } from "./geo";
import { altitudeFraction, globeNodes, hopPaths, orbitPaths, RF_RAYS } from "./scene3d";
import { CARRIER_COLORS } from "./traces";

const carriers = ["c1", "c2", "c3"];

describe("altitudeFraction", () => {
  it("is the altitude in Earth radii", () => {
    expect(altitudeFraction(EARTH_RADIUS_KM * 500)).toBe(0.5);
  });
});

describe("globeNodes", () => {
  it("places ground nodes on the surface and the selected satellites at their altitude", () => {
    const nodes = globeNodes(ISL_VIEW, { step: 0, satellites: new Set(["sat2"]) });
    expect(nodes.map((node) => node.id)).toEqual(["gw1", "ut1", "ut2", "sat2"]);
    expect(nodes[3]).toMatchObject({ kind: "satellite", lat: 0, lng: 20, altitude: altitudeFraction(1.05e6), label: "sat2 (regenerative) · alt 1050 km" });
    expect(nodes[0]?.altitude).toBeCloseTo(0.001);
  });

  it("skips nodes without position", () => {
    expect(globeNodes(PLAN_VIEW, { step: 1, satellites: new Set(["sat1"]) }).map((node) => node.id)).toEqual(["sat1", "gw1", "ut1"]);
  });
});

describe("orbitPaths", () => {
  it("draws the ring of each selected satellite that has one", () => {
    const [ring, ...rest] = orbitPaths(ISL_VIEW, new Set(["sat1", "sat2"]));
    expect(rest).toEqual([]);
    expect(ring).toMatchObject({ id: "orbit sat1", kind: "orbit", dashed: false, label: "sat1 orbit" });
    expect(ring?.points[1]).toEqual([30, -170, altitudeFraction(1.06e6)]);
    expect(orbitPaths(ISL_VIEW, new Set(["sat2"]))).toEqual([]);
  });
});

describe("hopPaths", () => {
  it("draws an optical hop as one line at the satellite altitudes", () => {
    const optical = hopPaths(ISL_VIEW, { step: 0, selectedCarrier: null, carriers }).filter((path) => path.kind === "optical");
    expect(optical).toHaveLength(1);
    expect(optical[0]).toMatchObject({ color: "rgba(243, 167, 18, 1)", dashed: false });
    expect(optical[0]?.points).toEqual([
      [0, 10, altitudeFraction(1.05e6)],
      [0, 20, altitudeFraction(1.05e6)],
    ]);
  });

  it("draws an RF hop as a fan of rays from the satellite plus its footprint", () => {
    const paths = hopPaths(PLAN_VIEW, { step: 0, selectedCarrier: null, carriers });
    const first = paths.filter((path) => path.id.startsWith("hop 0 "));
    expect(first.map((path) => path.kind)).toEqual([...Array(RF_RAYS).fill("rf_ray"), "footprint"]);
    expect(first[0]?.points[0]).toEqual([0, 10, altitudeFraction(1.05e6)]);
    expect(first[0]?.points[1]?.[2]).toBeCloseTo(0.001);
    expect(first.at(-1)?.points).toHaveLength(RF_RAYS + 1);
  });

  it("dashes backups in the carrier colour when no carrier is selected", () => {
    const paths = hopPaths(PLAN_VIEW, { step: 1, selectedCarrier: null, carriers });
    const backup = paths.find((path) => path.label.includes("backup"));
    expect(backup?.dashed).toBe(true);
    expect(backup?.color).toBe("rgba(44, 165, 141, 0.45)");
    expect(CARRIER_COLORS[0]).toBe("#2ca58d");
  });

  it("draws only the selected carrier, in red", () => {
    const paths = hopPaths(PLAN_VIEW, { step: 0, selectedCarrier: "c1", carriers });
    expect(paths.length).toBeGreaterThan(0);
    expect(paths.every((path) => path.label.startsWith("c1 "))).toBe(true);
    expect(paths[0]?.color).toBe("rgba(255, 45, 45, 0.45)");
    expect(paths.find((path) => path.kind === "footprint")?.color).toBe("rgba(255, 45, 45, 0.9)");
    const optical = hopPaths(ISL_VIEW, { step: 0, selectedCarrier: "c3", carriers }).find((path) => path.kind === "optical");
    expect(optical?.color).toBe("rgba(255, 45, 45, 1)");
    expect(hopPaths(ISL_VIEW, { step: 0, selectedCarrier: "c9", carriers })).toEqual([]);
  });
});
