import { describe, expect, it } from "vitest";

import { ISL_VIEW, PLAN_VIEW } from "../test/fixtures";
import { CARRIER_COLORS, carrierColor, flatMapLayout, hopColor, hopTraces, nodeTraces, orbitTraces, SELECTED_CARRIER_COLOR } from "./traces";

type Trace = Record<string, unknown> & { line: Record<string, unknown> };

const carriers = ["c1", "c2", "c3"];

describe("carrierColor", () => {
  it("cycles the palette by carrier index and uses the first colour for unknown carriers", () => {
    const ids = CARRIER_COLORS.map((_, index) => `c${index}`).concat("extra");
    expect(carrierColor("c1", ids)).toBe(CARRIER_COLORS[1]);
    expect(carrierColor("extra", ids)).toBe(CARRIER_COLORS[0]);
    expect(carrierColor("missing", ids)).toBe(CARRIER_COLORS[0]);
  });
});

describe("nodeTraces", () => {
  it("gives one marker trace per kind with the positions of the step", () => {
    const traces = nodeTraces(PLAN_VIEW, 1) as Trace[];
    expect(traces.map((trace) => trace.name)).toEqual(["Satellites", "Gateways", "User terminals"]);
    expect(traces[0]).toMatchObject({ lat: [1], lon: [10], text: ["sat1"], hovertext: ["sat1 (transparent)<br>alt 1050 km"] });
    expect(traces[2]?.text).toEqual(["ut1"]);
  });

  it("draws only the given satellites and skips kinds without nodes", () => {
    const traces = nodeTraces(ISL_VIEW, 0, { satellites: new Set(["sat2"]) }) as Trace[];
    expect(traces[0]?.text).toEqual(["sat2"]);
    const noGateway = { ...PLAN_VIEW, nodes: PLAN_VIEW.nodes.filter((track) => track.kind !== "gateway") };
    expect((nodeTraces(noGateway, 0, { satellites: new Set() }) as Trace[]).map((trace) => trace.name)).toEqual(["User terminals"]);
  });

  it("shows an unknown altitude as 0 km", () => {
    const view = { ...PLAN_VIEW, nodes: [{ ...PLAN_VIEW.nodes[0]!, alt_m: [null, null, null] }] };
    expect((nodeTraces(view, 0) as Trace[])[0]?.hovertext).toEqual(["sat1 (transparent)<br>alt 0 km"]);
  });
});

describe("orbitTraces", () => {
  it("draws the rings of the given satellites with one legend entry, broken at the antimeridian", () => {
    const traces = orbitTraces(ISL_VIEW, new Set(["sat1", "sat2"])) as Trace[];
    expect(traces).toHaveLength(1);
    expect(traces[0]).toMatchObject({ name: "Orbits", showlegend: true, lat: [0, null, 30, 0], lon: [170, null, -170, -150] });
    expect(orbitTraces(ISL_VIEW, new Set(["sat2"]))).toEqual([]);
  });

  it("shows the legend once for several rings", () => {
    const sat2 = { ...ISL_VIEW.nodes[4]!, orbit: ISL_VIEW.nodes[0]!.orbit };
    const traces = orbitTraces({ ...ISL_VIEW, nodes: [ISL_VIEW.nodes[0]!, sat2] }, new Set(["sat1", "sat2"])) as Trace[];
    expect(traces.map((trace) => trace.showlegend)).toEqual([true, false]);
  });
});

describe("hopTraces", () => {
  it("draws RF hops as filled wedges and optical hops as one thin line", () => {
    const traces = hopTraces(ISL_VIEW, { step: 0, selectedCarrier: null, carriers }) as Trace[];
    const optical = traces.filter((trace) => trace.name === "c3 primary optical");
    expect(optical).toHaveLength(1);
    expect(optical[0]).toMatchObject({ lat: [0, 0], lon: [10, 20], line: { color: CARRIER_COLORS[2], width: 1.5, dash: "solid" } });
    expect(optical[0]?.fill).toBeUndefined();
    const rf = traces[0]!;
    expect(rf).toMatchObject({ name: "c1 primary RF", fill: "toself", fillcolor: "rgba(44, 165, 141, 0.25)", line: { width: 1, dash: "solid" } });
    expect((rf.lat as number[])[0]).toBe(0);
    expect((rf.lon as number[]).at(-1)).toBe(10);
  });

  it("shows one legend entry per carrier, role and technology and dashes backups", () => {
    const traces = hopTraces(PLAN_VIEW, { step: 0, selectedCarrier: null, carriers }) as Trace[];
    expect(traces.map((trace) => [trace.name, trace.showlegend])).toEqual([
      ["c1 primary RF", true],
      ["c1 primary RF", false],
      ["c1 backup RF", true],
      ["c1 backup RF", false],
      ["c1 primary RF", false],
      ["c1 primary RF", false],
    ]);
    expect(traces[2]?.line).toMatchObject({ dash: "dash" });
  });

  it("draws only the selected carrier, in red", () => {
    const traces = hopTraces(PLAN_VIEW, { step: 2, selectedCarrier: "c2", carriers }) as Trace[];
    expect(traces.map((trace) => [trace.name, trace.line.color])).toEqual([
      ["c2 primary RF", SELECTED_CARRIER_COLOR],
      ["c2 primary RF", SELECTED_CARRIER_COLOR],
    ]);
    expect(hopTraces(PLAN_VIEW, { step: 2, selectedCarrier: "c1", carriers })).toEqual([]);
  });
});

describe("hopColor", () => {
  it("uses the carrier colour with no selection, red for the selected carrier and hides the others", () => {
    expect(hopColor("c2", { selectedCarrier: null, carriers })).toBe(CARRIER_COLORS[1]);
    expect(hopColor("c2", { selectedCarrier: "c2", carriers })).toBe(SELECTED_CARRIER_COLOR);
    expect(hopColor("c1", { selectedCarrier: "c2", carriers })).toBeNull();
  });
});

describe("flatMapLayout", () => {
  it("centres an equirectangular map zoomed by the scale", () => {
    const geoOf = (layout: ReturnType<typeof flatMapLayout>) => layout.geo as { projection: unknown; center: unknown };
    const layout = flatMapLayout({ center: { lat: 5, lon: 1 }, scale: 4 });
    expect(geoOf(layout).projection).toEqual({ type: "equirectangular", scale: 4 });
    expect(geoOf(layout).center).toEqual({ lon: 1, lat: 5 });
    expect(layout.uirevision).toBe("flat");
    expect(geoOf(flatMapLayout({ center: { lat: 0, lon: 0 } })).projection).toMatchObject({ scale: 1 });
  });
});
