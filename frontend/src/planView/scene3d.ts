// Data for the globe.gl 3D view (ADR-E2EPS-037): plain objects that the Globe3D component hands to globe.gl.
import type { NodeTrack, PlanView } from "../api/types";
import { positionAt } from "./frame";
import { EARTH_RADIUS_KM, type LatLon } from "./geo";
import { hopSegments, nodeKinds, rfBeam, withAlpha } from "./hops";
import { carrierColor, FADED_OPACITY } from "./traces";

export const RF_RAYS = 12;
const ORBIT_COLOR = "rgba(160, 190, 230, 0.35)";
// Lifts ground-level lines just above the globe surface so they are not hidden by it.
const SURFACE_ALTITUDE = 0.001;

export interface GlobeNode {
  id: string;
  kind: NodeTrack["kind"];
  subtype: string;
  lat: number;
  lng: number;
  /** Altitude as a fraction of the Earth radius, as globe.gl expects. */
  altitude: number;
  label: string;
}

export type GlobePathKind = "orbit" | "optical" | "rf_ray" | "footprint";

export interface GlobePath {
  id: string;
  kind: GlobePathKind;
  points: [number, number, number][];
  color: string;
  dashed: boolean;
  label: string;
}

export function altitudeFraction(altM: number): number {
  return altM / (EARTH_RADIUS_KM * 1000);
}

/** Ground nodes and the ``satellites`` placed at ``step``. */
export function globeNodes(view: PlanView, { step, satellites }: { step: number; satellites: Set<string> }): GlobeNode[] {
  return view.nodes.flatMap((track) => {
    const point = positionAt(track, step);
    if (!point || (track.kind === "satellite" && !satellites.has(track.node_id))) {
      return [];
    }
    const altitude = track.kind === "satellite" ? altitudeFraction(point.altM) : SURFACE_ALTITUDE;
    const label = `${track.node_id} (${track.subtype}) · alt ${(point.altM / 1000).toFixed(0)} km`;
    return [{ id: track.node_id, kind: track.kind, subtype: track.subtype, lat: point.lat, lng: point.lon, altitude, label }];
  });
}

/** Orbit ring of each of the ``satellites`` that has one. */
export function orbitPaths(view: PlanView, satellites: Set<string>): GlobePath[] {
  return view.nodes.flatMap((track) => {
    const orbit = track.orbit;
    if (!orbit || !satellites.has(track.node_id)) {
      return [];
    }
    const points = orbit.lat_deg.map((lat, index): [number, number, number] => [
      lat,
      orbit.lon_deg[index] as number,
      altitudeFraction(orbit.alt_m[index] as number),
    ]);
    return [{ id: `orbit ${track.node_id}`, kind: "orbit", points, color: ORBIT_COLOR, dashed: false, label: `${track.node_id} orbit` }];
  });
}

const surface = (point: LatLon): [number, number, number] => [point.lat, point.lon, SURFACE_ALTITUDE];

/**
 * Hops of the paths active at ``step``: optical hops as one laser line, RF hops as a spread beam (rays from the satellite
 * to the footprint around the ground end, plus the footprint). Backups are dashed; unselected carriers are faded.
 */
export function hopPaths(
  view: PlanView,
  { step, selectedCarrier, carriers }: { step: number; selectedCarrier: string | null; carriers: string[] },
): GlobePath[] {
  const kinds = nodeKinds(view);
  return hopSegments(view, step).flatMap((segment, index) => {
    const highlighted = selectedCarrier === null || selectedCarrier === segment.carrierId;
    const base = carrierColor(segment.carrierId, carriers);
    const dashed = segment.rank > 0;
    const id = `hop ${index}`;
    const beam = rfBeam(segment, kinds, { samples: RF_RAYS });
    if (!beam) {
      const color = withAlpha(base, highlighted ? 1 : FADED_OPACITY);
      const ends = [segment.from, segment.to].map((point): [number, number, number] => [point.lat, point.lon, altitudeFraction(point.altM)]);
      return [{ id, kind: "optical", points: ends, color, dashed, label: segment.label }];
    }
    const apex: [number, number, number] = [beam.apex.lat, beam.apex.lon, altitudeFraction(beam.apex.altM)];
    const rayColor = withAlpha(base, highlighted ? 0.45 : FADED_OPACITY / 2);
    const rays = beam.footprint.slice(0, -1).map(
      (point, ray): GlobePath => ({ id: `${id} ray ${ray}`, kind: "rf_ray", points: [apex, surface(point)], color: rayColor, dashed, label: segment.label }),
    );
    const footprint: GlobePath = {
      id: `${id} footprint`,
      kind: "footprint",
      points: beam.footprint.map(surface),
      color: withAlpha(base, highlighted ? 0.9 : FADED_OPACITY),
      dashed,
      label: segment.label,
    };
    return [...rays, footprint];
  });
}
