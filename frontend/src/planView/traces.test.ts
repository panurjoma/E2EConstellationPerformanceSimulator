import { describe, expect, it } from "vitest";

import { PLAN_VIEW } from "../test/fixtures";
import { CARRIER_COLORS, carrierColor, FADED_OPACITY, globeLayout, nodeTraces, pathTraces } from "./traces";

type Trace = Record<string, unknown> & { line: Record<string, unknown> };

const projectionOf = (layout: ReturnType<typeof globeLayout>) => (layout.geo as { projection: unknown }).projection;

describe("carrierColor", () => {
  it("cycles the palette by carrier index and uses the first colour for unknown carriers", () => {
    const carriers = CARRIER_COLORS.map((_, index) => `c${index}`).concat("extra");
    expect(carrierColor("c1", carriers)).toBe(CARRIER_COLORS[1]);
    expect(carrierColor("extra", carriers)).toBe(CARRIER_COLORS[0]);
    expect(carrierColor("missing", carriers)).toBe(CARRIER_COLORS[0]);
  });
});

describe("nodeTraces", () => {
  it("gives one marker trace per kind with the positions of the step", () => {
    const traces = nodeTraces(PLAN_VIEW, 1) as Trace[];
    expect(traces.map((trace) => trace.name)).toEqual(["Satellites", "Gateways", "User terminals"]);
    expect(traces[0]).toMatchObject({ lat: [1], lon: [10], text: ["sat1"], hovertext: ["sat1 (transparent)<br>alt 1050 km"] });
    expect(traces[2]?.text).toEqual(["ut1"]);
  });

  it("skips kinds without nodes", () => {
    const view = { ...PLAN_VIEW, nodes: PLAN_VIEW.nodes.filter((track) => track.kind !== "gateway") };
    expect((nodeTraces(view, 0) as Trace[]).map((trace) => trace.name)).toEqual(["Satellites", "User terminals"]);
  });

  it("shows an unknown altitude as 0 km", () => {
    const view = { ...PLAN_VIEW, nodes: [{ ...PLAN_VIEW.nodes[0]!, alt_m: [null, null, null] }] };
    expect((nodeTraces(view, 0) as Trace[])[0]?.hovertext).toEqual(["sat1 (transparent)<br>alt 0 km"]);
  });
});

describe("pathTraces", () => {
  const carriers = ["c1", "c2"];

  it("groups the paths of each carrier into solid primaries and dashed backups", () => {
    const traces = pathTraces(PLAN_VIEW, { step: 0, selectedCarrier: null, carriers }) as Trace[];
    expect(traces.map((trace) => trace.name)).toEqual(["c1 primary", "c1 backup"]);
    const [primary, backup] = traces;
    expect(primary?.lat).toEqual([2, 0, 6, null, 2, 0, 8, null]);
    expect(primary?.line).toEqual({ color: CARRIER_COLORS[0], width: 3, dash: "solid" });
    expect(backup?.line).toMatchObject({ dash: "dash", width: 2 });
    expect(backup?.text).toEqual(Array(3).fill("c1 ut1 b1 backup 1: gw1 → sat1 → ut1").concat(null));
    expect(traces.every((trace) => trace.opacity === 1)).toBe(true);
  });

  it("fades the carriers that are not selected and skips paths with unplaced nodes", () => {
    const traces = pathTraces(PLAN_VIEW, { step: 1, selectedCarrier: "c1", carriers }) as Trace[];
    expect(traces.map((trace) => [trace.name, trace.opacity])).toEqual([
      ["c1 primary", 1],
      ["c1 backup", 1],
    ]);
    const atTwo = pathTraces(PLAN_VIEW, { step: 2, selectedCarrier: "c1", carriers }) as Trace[];
    expect(atTwo.map((trace) => [trace.name, trace.opacity, trace.line.color])).toEqual([["c2 primary", FADED_OPACITY, CARRIER_COLORS[1]]]);
  });
});

describe("globeLayout", () => {
  it("centres the orthographic globe", () => {
    const layout = globeLayout({ projection: "orthographic", center: { lat: 5, lon: 1 } });
    expect(projectionOf(layout)).toEqual({ type: "orthographic", rotation: { lon: 1, lat: 5 }, scale: 1 });
    expect((layout.geo as { center: unknown }).center).toEqual({ lon: 1, lat: 5 });
    expect(layout.uirevision).toBe("orthographic");
  });

  it("uses a flat map without rotation, zoomed by the scale", () => {
    const layout = globeLayout({ projection: "equirectangular", center: { lat: 5, lon: 1 }, scale: 4 });
    expect(projectionOf(layout)).toEqual({ type: "equirectangular", scale: 4 });
  });
});
