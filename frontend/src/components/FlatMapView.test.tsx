import { render } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ISL_VIEW } from "../test/fixtures";
import { FlatMapView } from "./FlatMapView";

const props = { view: ISL_VIEW, step: 0, selectedCarrier: null, carriers: ["c1", "c2", "c3"], satellites: new Set(["sat1"]) };

function drawn() {
  const [, data, layout] = vi.mocked(Plotly.react).mock.calls.at(-1) as unknown as [unknown, { name: string }[], { geo: { projection: { type: string; scale: number } } }];
  return { names: data.map((trace) => trace.name), layout };
}

describe("FlatMapView", () => {
  it("draws orbits under the hops under the nodes on a zoomed equirectangular map", () => {
    render(<FlatMapView {...props} showOrbits />);
    const { names, layout } = drawn();
    expect(names[0]).toBe("Orbits");
    expect(names).toContain("c3 primary optical");
    expect(names.slice(-3)).toEqual(["Satellites", "Gateways", "User terminals"]);
    expect(layout.geo.projection.type).toBe("equirectangular");
    expect(layout.geo.projection.scale).toBeGreaterThan(1);
  });

  it("hides the orbits", () => {
    render(<FlatMapView {...props} showOrbits={false} />);
    expect(drawn().names).not.toContain("Orbits");
  });
});
