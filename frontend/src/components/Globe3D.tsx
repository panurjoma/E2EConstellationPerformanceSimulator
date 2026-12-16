import Globe, { type GlobeInstance } from "globe.gl";
import { useEffect, useMemo, useRef } from "react";

import { viewCenter } from "../planView/frame";
import { nodeElement } from "../planView/nodeElement";
import { type GlobeNode, type GlobePath, globeNodes, hopPaths, orbitPaths } from "../planView/scene3d";
import type { SceneProps } from "./FlatMapView";

// Camera distance in Earth radii: close enough for a regional study, far enough to see the orbits around it.
const CAMERA_ALTITUDE = 1.4;
// Laser hops are a fat line this many pixels wide (three-globe passes pathStroke to LineMaterial.linewidth, in screen
// pixels despite the globe.gl docs saying degrees); every other path is a 1 px line.
const OPTICAL_STROKE = 3;

export interface Globe3DProps extends SceneProps {
  textureUrl: string;
}

/** globe.gl (three.js) 3D view: satellites as images at their altitude, orbit rings, RF beams and optical lines (ADR-E2EPS-037). */
export function Globe3D({ view, step, selectedCarrier, carriers, satellites, showOrbits, textureUrl }: Globe3DProps) {
  const element = useRef<HTMLDivElement>(null);
  const globe = useRef<GlobeInstance | null>(null);

  useEffect(() => {
    const node = element.current as HTMLDivElement;
    const instance = new Globe(node)
      .globeImageUrl(textureUrl)
      .backgroundColor("#0b1320")
      .width(node.clientWidth || 640)
      .height(node.clientHeight || 520)
      .htmlLat("lat")
      .htmlLng("lng")
      .htmlAltitude("altitude")
      .htmlElement((datum: object) => nodeElement(datum as GlobeNode))
      .htmlTransitionDuration(0)
      .pathPoints("points")
      .pathPointLat((point: [number, number, number]) => point[0])
      .pathPointLng((point: [number, number, number]) => point[1])
      .pathPointAlt((point: [number, number, number]) => point[2])
      .pathColor("color")
      .pathLabel("label")
      .pathStroke((path: object) => ((path as GlobePath).kind === "optical" ? OPTICAL_STROKE : null))
      .pathDashLength((path: object) => ((path as GlobePath).dashed ? 0.04 : 1))
      .pathDashGap((path: object) => ((path as GlobePath).dashed ? 0.03 : 0))
      .pathResolution(1)
      .pathTransitionDuration(0);
    globe.current = instance;
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(() => instance.width(node.clientWidth).height(node.clientHeight));
    observer?.observe(node);
    return () => {
      observer?.disconnect();
      instance._destructor();
      globe.current = null;
    };
  }, [textureUrl]);

  const center = useMemo(() => viewCenter(view), [view]);
  useEffect(() => {
    globe.current?.pointOfView({ lat: center.lat, lng: center.lon, altitude: CAMERA_ALTITUDE });
  }, [center]);

  const nodes = useMemo(() => globeNodes(view, { step, satellites }), [view, step, satellites]);
  const paths = useMemo(
    () => [...(showOrbits ? orbitPaths(view, satellites) : []), ...hopPaths(view, { step, selectedCarrier, carriers })],
    [view, step, selectedCarrier, carriers, satellites, showOrbits],
  );
  useEffect(() => {
    globe.current?.htmlElementsData(nodes);
  }, [nodes]);
  useEffect(() => {
    globe.current?.pathsData(paths);
  }, [paths]);

  return <div ref={element} className="globe-3d" role="img" aria-label="Plan view 3D globe" />;
}
