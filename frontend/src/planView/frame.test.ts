import { describe, expect, it } from "vitest";

import type { NodeTrack } from "../api/types";
import { PLAN_VIEW } from "../test/fixtures";
import { activeEntries, fitScale, pathPoints, positionAt, positionsAt, scheduledCarriers, viewCenter, viewSpan } from "./frame";

const ut2 = PLAN_VIEW.nodes[3] as NodeTrack;

describe("positionAt", () => {
  it("returns the position at a step", () => {
    expect(positionAt(ut2, 2)).toEqual({ lat: 8, lon: -0.4, altM: 0 });
  });

  it("is null for an undefined position or a step out of range", () => {
    expect(positionAt(ut2, 1)).toBeNull();
    expect(positionAt(ut2, 9)).toBeNull();
  });

  it("defaults a missing altitude to 0", () => {
    expect(positionAt({ ...ut2, alt_m: [] }, 0)).toEqual({ lat: 8, lon: -0.5, altM: 0 });
  });
});

describe("positionsAt", () => {
  it("skips nodes without position", () => {
    expect([...positionsAt(PLAN_VIEW, 1).keys()]).toEqual(["sat1", "gw1", "ut1"]);
  });
});

describe("activeEntries", () => {
  it("returns the entries scheduled at a step", () => {
    expect(activeEntries(PLAN_VIEW, 0).map((entry) => entry.entry_index)).toEqual([0]);
    expect(activeEntries(PLAN_VIEW, 1).map((entry) => entry.entry_index)).toEqual([0, 1]);
  });
});

describe("pathPoints", () => {
  const positions = positionsAt(PLAN_VIEW, 1);

  it("returns the points in signal-flow order", () => {
    expect(pathPoints(["gw1", "sat1"], positions)?.map((point) => point.lon)).toEqual([1.5, 10]);
  });

  it("is null when a node has no position", () => {
    expect(pathPoints(["gw1", "sat1", "ut2"], positions)).toBeNull();
  });
});

describe("viewCenter", () => {
  it("averages the ground nodes with a circular mean of longitude", () => {
    const center = viewCenter(PLAN_VIEW);
    expect(center.lat).toBeCloseTo(16 / 3);
    expect(center.lon).toBeCloseTo((1.5 + 0.3 - 0.5) / 3, 2);
  });

  it("wraps across the antimeridian", () => {
    const track = (lon: number): NodeTrack => ({ ...ut2, lat_deg: [0], lon_deg: [lon] });
    expect(Math.abs(viewCenter({ ...PLAN_VIEW, nodes: [track(179), track(-179)] }).lon)).toBeCloseTo(180);
  });

  it("is the origin without ground nodes", () => {
    expect(viewCenter({ ...PLAN_VIEW, nodes: [PLAN_VIEW.nodes[0] as NodeTrack] })).toEqual({ lat: 0, lon: 0 });
  });
});

describe("viewSpan", () => {
  it("is the largest great-circle distance from the centre to a node at step 0", () => {
    const track = (lat: number, lon: number): NodeTrack => ({ ...ut2, lat_deg: [lat], lon_deg: [lon] });
    expect(viewSpan({ ...PLAN_VIEW, nodes: [track(0, 10), track(0, -30)] }, { lat: 0, lon: 0 })).toBeCloseTo(30);
    expect(viewSpan({ ...PLAN_VIEW, nodes: [track(0, 0)] }, { lat: 0, lon: 0 })).toBe(0);
  });

  it("ignores satellites", () => {
    const sat = { ...ut2, kind: "satellite", lat_deg: [0], lon_deg: [120] } as NodeTrack;
    expect(viewSpan({ ...PLAN_VIEW, nodes: [{ ...ut2, lat_deg: [0], lon_deg: [10] }, sat] }, { lat: 0, lon: 0 })).toBeCloseTo(10);
  });

  it("is 0 without positioned nodes", () => {
    expect(viewSpan({ ...PLAN_VIEW, nodes: [{ ...ut2, lat_deg: [null], lon_deg: [null] }] }, { lat: 0, lon: 0 })).toBe(0);
  });
});

describe("fitScale", () => {
  it("zooms in on small spans and clamps to the whole view and the maximum", () => {
    expect(fitScale(6)).toBe(10);
    expect(fitScale(120)).toBe(1);
    expect(fitScale(1)).toBe(20);
    expect(fitScale(0, { maxScale: 8 })).toBe(8);
  });
});

describe("scheduledCarriers", () => {
  it("lists carriers in first-appearance order", () => {
    expect(scheduledCarriers({ ...PLAN_VIEW, entries: [...PLAN_VIEW.entries, ...PLAN_VIEW.entries] })).toEqual(["c1", "c2"]);
  });
});
