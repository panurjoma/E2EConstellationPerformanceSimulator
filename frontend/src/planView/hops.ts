import type { LinkTechnology, NodeTrack, PathView, PlanView } from "../api/types";
import { activeEntries, type GeoPoint, pathPoints, positionsAt } from "./frame";
import { arcAround, bearingDeg, type LatLon } from "./geo";

export type SatelliteFilter = "all" | "in_use";

/** Illustrative radius of an RF beam footprint; the model has antenna gains, not beam widths (ADR-E2EPS-037). */
export const FOOTPRINT_RADIUS_KM = 150;

export interface HopSegment {
  entryIndex: number;
  carrierId: string;
  terminalId: string;
  beamId: string;
  rank: number;
  tx: string;
  rx: string;
  technology: LinkTechnology;
  linkClass: string | null;
  from: GeoPoint;
  to: GeoPoint;
  label: string;
}

export interface RfBeam {
  apex: GeoPoint;
  ground: GeoPoint;
  footprint: LatLon[];
  /** Closed outline from the satellite sub-point around the far side of the footprint, for flat maps. */
  wedge: LatLon[];
}

export function nodeKinds(view: PlanView): Map<string, NodeTrack["kind"]> {
  return new Map(view.nodes.map((track) => [track.node_id, track.kind]));
}

/** Technology of hop ``index`` from the backend descriptor; otherwise optical between satellites (only optical ISLs exist) and RF. */
export function hopTechnology(path: PathView, index: number, kinds: Map<string, NodeTrack["kind"]>): LinkTechnology {
  const known = path.hops?.[index]?.technology;
  if (known) {
    return known;
  }
  const ends = [path.nodes[index], path.nodes[index + 1]];
  return ends.every((node) => node !== undefined && kinds.get(node) === "satellite") ? "optical" : "rf";
}

/** Every hop of every path of the entries active at ``step``, skipping paths with an unplaced node. */
export function hopSegments(view: PlanView, step: number): HopSegment[] {
  const positions = positionsAt(view, step);
  const kinds = nodeKinds(view);
  return activeEntries(view, step).flatMap((entry) =>
    entry.terminals.flatMap((terminal) =>
      terminal.paths.flatMap((path) => {
        const points = pathPoints(path.nodes, positions);
        if (!points) {
          return [];
        }
        const role = path.rank === 0 ? "primary" : `backup ${path.rank}`;
        return points.slice(1).map((to, index) => {
          const [tx, rx] = [path.nodes[index] as string, path.nodes[index + 1] as string];
          const technology = hopTechnology(path, index, kinds);
          const linkClass = path.hops?.[index]?.link_class ?? null;
          return {
            entryIndex: entry.entry_index,
            carrierId: entry.carrier_id,
            terminalId: terminal.terminal_id,
            beamId: path.beam_id,
            rank: path.rank,
            tx,
            rx,
            technology,
            linkClass,
            from: points[index] as GeoPoint,
            to,
            label: `${entry.carrier_id} ${terminal.terminal_id} ${path.beam_id} ${role}: ${tx} → ${rx} (${linkClass ?? technology}, ${technology === "rf" ? "RF" : "optical"})`,
          };
        });
      }),
    ),
  );
}

/** Satellites on a primary or backup path of an entry active at ``step``; only the ``carrierId``'s when given. */
export function satellitesInUse(view: PlanView, step: number, { carrierId = null }: { carrierId?: string | null } = {}): Set<string> {
  const kinds = nodeKinds(view);
  const entries = activeEntries(view, step).filter((entry) => carrierId === null || entry.carrier_id === carrierId);
  const nodes = entries.flatMap((entry) => entry.terminals.flatMap((terminal) => terminal.paths.flatMap((path) => path.nodes)));
  return new Set(nodes.filter((node) => kinds.get(node) === "satellite"));
}

/** Satellites to draw at ``step``; "in use" follows the selected carrier when there is one. */
export function visibleSatellites(
  view: PlanView,
  { step, filter, carrierId = null }: { step: number; filter: SatelliteFilter; carrierId?: string | null },
): Set<string> {
  if (filter === "in_use") {
    return satellitesInUse(view, step, { carrierId });
  }
  return new Set(view.nodes.filter((track) => track.kind === "satellite").map((track) => track.node_id));
}

/** Spread beam of an RF hop between a satellite and a ground node: apex at the satellite, footprint around the ground end. */
export function rfBeam(
  segment: HopSegment,
  kinds: Map<string, NodeTrack["kind"]>,
  { radiusKm = FOOTPRINT_RADIUS_KM, samples = 24 }: { radiusKm?: number; samples?: number } = {},
): RfBeam | null {
  const txSatellite = kinds.get(segment.tx) === "satellite";
  const rxSatellite = kinds.get(segment.rx) === "satellite";
  if (segment.technology !== "rf" || txSatellite === rxSatellite) {
    return null;
  }
  const [apex, ground] = txSatellite ? [segment.from, segment.to] : [segment.to, segment.from];
  const bearing = bearingDeg(ground, apex);
  const far = arcAround(ground, { radiusKm, fromDeg: bearing + 90, toDeg: bearing + 270, samples });
  const subPoint = { lat: apex.lat, lon: apex.lon };
  return { apex, ground, footprint: arcAround(ground, { radiusKm, samples }), wedge: [subPoint, ...far, subPoint] };
}

/** ``#rrggbb`` as ``rgba(r, g, b, alpha)``. */
export function withAlpha(hex: string, alpha: number): string {
  const value = Number.parseInt(hex.slice(1), 16);
  return `rgba(${(value >> 16) & 255}, ${(value >> 8) & 255}, ${value & 255}, ${alpha})`;
}
