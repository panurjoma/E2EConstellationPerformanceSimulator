import type { EntryView, NodeTrack, PlanView } from "../api/types";

export interface GeoPoint {
  lat: number;
  lon: number;
  altM: number;
}

/** Position of a node at a step, or ``null`` when the step is out of range or the position is undefined. */
export function positionAt(track: NodeTrack, step: number): GeoPoint | null {
  const lat = track.lat_deg[step];
  const lon = track.lon_deg[step];
  if (lat === undefined || lat === null || lon === undefined || lon === null) {
    return null;
  }
  return { lat, lon, altM: track.alt_m[step] ?? 0 };
}

export function positionsAt(view: PlanView, step: number): Map<string, GeoPoint> {
  const positions = new Map<string, GeoPoint>();
  for (const track of view.nodes) {
    const point = positionAt(track, step);
    if (point) {
      positions.set(track.node_id, point);
    }
  }
  return positions;
}

/** Entries scheduled at a step. */
export function activeEntries(view: PlanView, step: number): EntryView[] {
  return view.entries.filter((entry) => entry.steps.includes(step));
}

/** Points of a path in signal-flow order; ``null`` when a node has no position (for example an unknown id). */
export function pathPoints(nodes: string[], positions: Map<string, GeoPoint>): GeoPoint[] | null {
  const points = nodes.map((node) => positions.get(node));
  return points.every((point): point is GeoPoint => point !== undefined) ? points : null;
}

/** Centre of the ground nodes at step 0 (circular mean of longitudes), to orient the globe. */
export function viewCenter(view: PlanView): { lat: number; lon: number } {
  const ground = view.nodes
    .filter((track) => track.kind !== "satellite")
    .map((track) => positionAt(track, 0))
    .filter((point): point is GeoPoint => point !== null);
  if (ground.length === 0) {
    return { lat: 0, lon: 0 };
  }
  const radians = Math.PI / 180;
  const x = ground.reduce((sum, point) => sum + Math.cos(point.lon * radians), 0);
  const y = ground.reduce((sum, point) => sum + Math.sin(point.lon * radians), 0);
  const lat = ground.reduce((sum, point) => sum + point.lat, 0) / ground.length;
  return { lat, lon: Math.atan2(y, x) / radians };
}

/** Largest great-circle distance (degrees) from `center` to any ground node at step 0 (satellites span the globe). */
export function viewSpan(view: PlanView, center: { lat: number; lon: number }): number {
  const radians = Math.PI / 180;
  const distances = view.nodes
    .filter((track) => track.kind !== "satellite")
    .map((track) => positionAt(track, 0))
    .filter((point): point is GeoPoint => point !== null)
    .map((point) => {
      const cosine =
        Math.sin(center.lat * radians) * Math.sin(point.lat * radians) +
        Math.cos(center.lat * radians) * Math.cos(point.lat * radians) * Math.cos((point.lon - center.lon) * radians);
      return Math.acos(Math.min(1, Math.max(-1, cosine))) / radians;
    });
  return Math.max(0, ...distances);
}

/** Plotly geo zoom showing a `spanDeg` radius with margin, from 1 (whole view) up to `maxScale`. */
export function fitScale(spanDeg: number, { maxScale = 20 }: { maxScale?: number } = {}): number {
  return spanDeg <= 0 ? maxScale : Math.min(maxScale, Math.max(1, 60 / spanDeg));
}

/** Carrier ids scheduled in the plan view, in first-appearance order. */
export function scheduledCarriers(view: PlanView): string[] {
  return [...new Set(view.entries.map((entry) => entry.carrier_id))];
}
