import { describe, expect, it } from "vitest";

import type { PathView } from "../api/types";
import { ISL_VIEW, PLAN_VIEW } from "../test/fixtures";
import { bearingDeg } from "./geo";
import { FOOTPRINT_RADIUS_KM, hopSegments, hopTechnology, nodeKinds, rfBeam, satellitesInUse, visibleSatellites, withAlpha } from "./hops";

const kinds = nodeKinds(ISL_VIEW);

describe("nodeKinds", () => {
  it("maps each node to its kind", () => {
    expect(kinds.get("sat2")).toBe("satellite");
    expect(kinds.get("gw1")).toBe("gateway");
  });
});

describe("hopTechnology", () => {
  const path: PathView = { beam_id: "b", rank: 0, nodes: ["gw1", "sat1", "sat2", "ut1"], hops: [{ tx: "gw1", rx: "sat1", technology: "optical" }] };

  it("uses the backend technology when known", () => {
    expect(hopTechnology(path, 0, kinds)).toBe("optical");
  });

  it("falls back to optical between satellites and RF otherwise", () => {
    expect(hopTechnology(path, 1, kinds)).toBe("optical");
    expect(hopTechnology(path, 2, kinds)).toBe("rf");
    expect(hopTechnology({ ...path, nodes: ["sat1", "ghost"], hops: undefined }, 0, kinds)).toBe("rf");
    expect(hopTechnology({ ...path, nodes: ["sat1"], hops: undefined }, 0, kinds)).toBe("rf");
  });
});

describe("hopSegments", () => {
  it("lists every hop of the active paths with its technology, link class and label", () => {
    const segments = hopSegments(ISL_VIEW, 0);
    expect(segments.map((segment) => [segment.carrierId, segment.tx, segment.rx, segment.technology, segment.rank])).toEqual([
      ["c1", "gw1", "sat1", "rf", 0],
      ["c1", "sat1", "ut1", "rf", 0],
      ["c1", "gw1", "sat1", "rf", 1],
      ["c1", "sat1", "ut1", "rf", 1],
      ["c1", "gw1", "sat1", "rf", 0],
      ["c1", "sat1", "ut2", "rf", 0],
      ["c3", "gw1", "sat1", "rf", 0],
      ["c3", "sat1", "sat2", "optical", 0],
      ["c3", "sat2", "ut1", "rf", 0],
    ]);
    expect(segments[0]?.label).toBe("c1 ut1 b1 primary: gw1 → sat1 (feeder_uplink, RF)");
    expect(segments[2]?.label).toBe("c1 ut1 b1 backup 1: gw1 → sat1 (rf, RF)");
    expect(segments[7]).toMatchObject({ linkClass: "ISL", from: { lat: 0, lon: 10, altM: 1.05e6 }, to: { lat: 0, lon: 20, altM: 1.05e6 } });
    expect(segments[7]?.label).toBe("c3 ut1 b3 primary: sat1 → sat2 (ISL, optical)");
  });

  it("skips paths with a node without position", () => {
    expect(hopSegments(PLAN_VIEW, 1).map((segment) => segment.terminalId)).toEqual(["ut1", "ut1", "ut1", "ut1"]);
  });
});

describe("satellitesInUse and visibleSatellites", () => {
  it("collects the satellites of the active paths", () => {
    expect(satellitesInUse(ISL_VIEW, 0)).toEqual(new Set(["sat1", "sat2"]));
    expect(satellitesInUse(ISL_VIEW, 2)).toEqual(new Set(["sat1"]));
    expect(visibleSatellites(ISL_VIEW, { step: 2, filter: "in_use" })).toEqual(new Set(["sat1"]));
  });

  it("keeps only the selected carrier's satellites", () => {
    expect(satellitesInUse(ISL_VIEW, 0, { carrierId: "c3" })).toEqual(new Set(["sat1", "sat2"]));
    expect(visibleSatellites(ISL_VIEW, { step: 0, filter: "in_use", carrierId: "c9" })).toEqual(new Set());
  });

  it("shows every satellite with the all filter", () => {
    expect(visibleSatellites(ISL_VIEW, { step: 2, filter: "all" })).toEqual(new Set(["sat1", "sat2"]));
  });
});

describe("rfBeam", () => {
  const [uplink, downlink, , , , , , isl] = hopSegments(ISL_VIEW, 0);

  it("puts the apex at the satellite and the footprint around the ground end, either direction", () => {
    const up = rfBeam(uplink!, kinds, { samples: 4 });
    expect(up?.apex).toEqual(uplink?.to);
    expect(up?.ground).toEqual(uplink?.from);
    expect(up?.footprint).toHaveLength(5);
    const down = rfBeam(downlink!, kinds);
    expect(down?.apex).toEqual(downlink?.from);
    expect(down?.footprint).toHaveLength(25);
  });

  it("outlines a wedge from the satellite sub-point around the far side of the footprint", () => {
    const beam = rfBeam(uplink!, kinds, { radiusKm: FOOTPRINT_RADIUS_KM, samples: 4 })!;
    const subPoint = { lat: beam.apex.lat, lon: beam.apex.lon };
    expect(beam.wedge[0]).toEqual(subPoint);
    expect(beam.wedge.at(-1)).toEqual(subPoint);
    const towardsSatellite = bearingDeg(beam.ground, beam.apex);
    const farSide = bearingDeg(beam.ground, beam.wedge[3]!);
    expect(((farSide - towardsSatellite + 360) % 360) - 180).toBeCloseTo(0, 6);
  });

  it("is null for optical hops and for hops not between a satellite and the ground", () => {
    expect(rfBeam(isl!, kinds)).toBeNull();
    expect(rfBeam({ ...isl!, technology: "rf" }, kinds)).toBeNull();
    expect(rfBeam({ ...uplink!, tx: "ut1", rx: "gw1" }, kinds)).toBeNull();
  });
});

describe("withAlpha", () => {
  it("converts a hex colour to rgba", () => {
    expect(withAlpha("#e4572e", 0.25)).toBe("rgba(228, 87, 46, 0.25)");
  });
});
