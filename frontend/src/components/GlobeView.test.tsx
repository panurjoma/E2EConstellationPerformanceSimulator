import { render } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { PLAN_VIEW } from "../test/fixtures";
import { GlobeView } from "./GlobeView";

describe("GlobeView", () => {
  it("draws the paths under the nodes for the step and projection", () => {
    render(<GlobeView view={PLAN_VIEW} step={0} selectedCarrier={null} carriers={["c1", "c2"]} projection="equirectangular" />);
    const [, data, layout] = vi.mocked(Plotly.react).mock.calls[0] as unknown as [unknown, { name: string }[], { geo: { projection: unknown } }];
    expect(data.map((trace) => trace.name)).toEqual(["c1 primary", "c1 backup", "Satellites", "Gateways", "User terminals"]);
    expect(layout.geo.projection).toMatchObject({ type: "equirectangular" });
    expect((layout.geo.projection as { scale: number }).scale).toBeGreaterThan(1);
  });
});
