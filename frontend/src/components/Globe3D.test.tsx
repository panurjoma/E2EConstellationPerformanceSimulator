import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { GlobeNode, GlobePath } from "../planView/scene3d";
import { ISL_VIEW } from "../test/fixtures";
import { globeInstances, lastCall } from "../test/globeMock";
import { Globe3D } from "./Globe3D";

const props = { view: ISL_VIEW, step: 0, selectedCarrier: null, carriers: ["c1", "c2", "c3"], satellites: new Set(["sat1", "sat2"]), textureUrl: "/earth.jpg" };

const accessor = (method: string) => lastCall(globeInstances[0]!, method)?.[0] as (value: unknown) => unknown;
const pathsOf = () => lastCall(globeInstances[0]!, "pathsData")?.[0] as GlobePath[];

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Globe3D", () => {
  it("creates one globe with the texture, centred on the view", () => {
    render(<Globe3D {...props} showOrbits />);
    expect(screen.getByRole("img", { name: "Plan view 3D globe" })).toBeTruthy();
    expect(globeInstances).toHaveLength(1);
    const globe = globeInstances[0]!;
    expect(lastCall(globe, "globeImageUrl")).toEqual(["/earth.jpg"]);
    expect(lastCall(globe, "width")).toEqual([640]);
    expect(lastCall(globe, "height")).toEqual([520]);
    expect(lastCall(globe, "pointOfView")?.[0]).toMatchObject({ altitude: 1.4 });
  });

  it("hands the nodes as icons and the orbits, beams and laser lines as paths", () => {
    render(<Globe3D {...props} showOrbits />);
    const nodes = lastCall(globeInstances[0]!, "htmlElementsData")?.[0] as GlobeNode[];
    expect(nodes.map((node) => node.id)).toEqual(["sat1", "gw1", "ut1", "ut2", "sat2"]);
    expect((accessor("htmlElement")(nodes[0]) as HTMLImageElement).alt).toBe("sat1");
    const kinds = new Set(pathsOf().map((path) => path.kind));
    expect(kinds).toEqual(new Set(["orbit", "rf_ray", "footprint", "optical"]));
  });

  it("draws optical lines thicker and dashes backups", () => {
    render(<Globe3D {...props} showOrbits={false} />);
    const paths = pathsOf();
    expect(paths.some((path) => path.kind === "orbit")).toBe(false);
    const optical = paths.find((path) => path.kind === "optical");
    const backup = paths.find((path) => path.dashed)!;
    const solid = paths.find((path) => !path.dashed && path.kind === "rf_ray");
    expect(accessor("pathStroke")(optical)).toBe(3);
    expect(accessor("pathStroke")(solid)).toBeNull();
    expect(accessor("pathDashLength")(backup)).toBe(0.04);
    expect(accessor("pathDashGap")(backup)).toBe(0.03);
    expect(accessor("pathDashLength")(solid)).toBe(1);
    expect(accessor("pathDashGap")(solid)).toBe(0);
    const point = [1, 2, 3];
    expect([accessor("pathPointLat")(point), accessor("pathPointLng")(point), accessor("pathPointAlt")(point)]).toEqual([1, 2, 3]);
  });

  it("updates the data on a new step without recreating the globe", () => {
    const { rerender } = render(<Globe3D {...props} showOrbits={false} />);
    rerender(<Globe3D {...props} step={2} satellites={new Set(["sat1"])} showOrbits={false} />);
    expect(globeInstances).toHaveLength(1);
    const nodes = lastCall(globeInstances[0]!, "htmlElementsData")?.[0] as GlobeNode[];
    expect(nodes.map((node) => node.id)).toEqual(["sat1", "gw1", "ut1", "ut2"]);
  });

  it("follows the container size and releases the globe on unmount", () => {
    const observers: { callback: () => void; disconnect: ReturnType<typeof vi.fn> }[] = [];
    vi.stubGlobal(
      "ResizeObserver",
      class {
        disconnect = vi.fn();
        observe = vi.fn();
        constructor(public callback: () => void) {
          observers.push(this);
        }
      },
    );
    const { unmount } = render(<Globe3D {...props} showOrbits />);
    observers[0]!.callback();
    expect(lastCall(globeInstances[0]!, "width")).toEqual([0]);
    unmount();
    expect(observers[0]!.disconnect).toHaveBeenCalledOnce();
    expect(lastCall(globeInstances[0]!, "_destructor")).toEqual([]);
  });
});
