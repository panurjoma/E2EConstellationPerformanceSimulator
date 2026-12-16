import type { Data, Layout } from "plotly.js-dist-min";

import type { NodeTrack, PlanView } from "../api/types";
import { activeEntries, type GeoPoint, pathPoints, positionAt, positionsAt } from "./frame";

export type Projection = "orthographic" | "equirectangular";

export const CARRIER_COLORS = ["#e4572e", "#29335c", "#f3a712", "#669bbc", "#a8c686", "#8e44ad", "#17becf", "#d62728"];
export const FADED_OPACITY = 0.2;

const KIND_STYLE: Record<NodeTrack["kind"], { name: string; symbol: string; color: string; size: number }> = {
  satellite: { name: "Satellites", symbol: "diamond", color: "#1f77b4", size: 9 },
  gateway: { name: "Gateways", symbol: "square", color: "#2ca02c", size: 9 },
  user_terminal: { name: "User terminals", symbol: "circle", color: "#ff7f0e", size: 8 },
};

export function carrierColor(carrierId: string, carriers: string[]): string {
  const index = Math.max(carriers.indexOf(carrierId), 0);
  return CARRIER_COLORS[index % CARRIER_COLORS.length] as string;
}

/** One marker trace per node kind with the positions at ``step``. */
export function nodeTraces(view: PlanView, step: number): Data[] {
  return (Object.keys(KIND_STYLE) as NodeTrack["kind"][]).flatMap((kind) => {
    const style = KIND_STYLE[kind];
    const placed = view.nodes
      .filter((track) => track.kind === kind)
      .map((track) => ({ track, point: positionAt(track, step) }))
      .filter((item): item is { track: NodeTrack; point: GeoPoint } => item.point !== null);
    if (placed.length === 0) {
      return [];
    }
    return [
      {
        type: "scattergeo",
        mode: "text+markers",
        name: style.name,
        lat: placed.map((item) => item.point.lat),
        lon: placed.map((item) => item.point.lon),
        text: placed.map((item) => item.track.node_id),
        textposition: "top center",
        hovertext: placed.map(
          (item) => `${item.track.node_id} (${item.track.subtype})<br>alt ${(item.point.altM / 1000).toFixed(0)} km`,
        ),
        hoverinfo: "text",
        marker: { symbol: style.symbol, color: style.color, size: style.size, line: { width: 1, color: "#ffffff" } },
      } as Data,
    ];
  });
}

interface PathGroup {
  carrierId: string;
  primary: boolean;
  lat: (number | null)[];
  lon: (number | null)[];
  text: (string | null)[];
}

/**
 * Line traces of the scheduled paths at ``step``, one per carrier and role: primaries solid, backups dashed.
 * Paths of other carriers than ``selectedCarrier`` are faded; ``null`` highlights every carrier.
 */
export function pathTraces(
  view: PlanView,
  { step, selectedCarrier, carriers }: { step: number; selectedCarrier: string | null; carriers: string[] },
): Data[] {
  const positions = positionsAt(view, step);
  const groups = new Map<string, PathGroup>();
  for (const entry of activeEntries(view, step)) {
    for (const terminal of entry.terminals) {
      for (const path of terminal.paths) {
        const points = pathPoints(path.nodes, positions);
        if (!points) {
          continue;
        }
        const primary = path.rank === 0;
        const key = `${entry.carrier_id}|${primary}`;
        const group = groups.get(key) ?? { carrierId: entry.carrier_id, primary, lat: [], lon: [], text: [] };
        const label = `${entry.carrier_id} ${terminal.terminal_id} ${path.beam_id} ${primary ? "primary" : `backup ${path.rank}`}: ${path.nodes.join(" → ")}`;
        group.lat.push(...points.map((point) => point.lat), null);
        group.lon.push(...points.map((point) => point.lon), null);
        group.text.push(...points.map(() => label), null);
        groups.set(key, group);
      }
    }
  }
  return [...groups.values()].map(
    (group) =>
      ({
        type: "scattergeo",
        mode: "lines",
        name: `${group.carrierId} ${group.primary ? "primary" : "backup"}`,
        lat: group.lat,
        lon: group.lon,
        text: group.text,
        hoverinfo: "text",
        opacity: selectedCarrier === null || selectedCarrier === group.carrierId ? 1 : FADED_OPACITY,
        line: { color: carrierColor(group.carrierId, carriers), width: group.primary ? 3 : 2, dash: group.primary ? "solid" : "dash" },
      }) as Data,
  );
}

export function globeLayout({
  projection,
  center,
  scale = 1,
}: {
  projection: Projection;
  center: { lat: number; lon: number };
  scale?: number;
}): Partial<Layout> {
  return {
    margin: { l: 0, r: 0, t: 0, b: 0 },
    paper_bgcolor: "#0b1320",
    font: { color: "#e6edf3" },
    showlegend: true,
    legend: { x: 0, y: 1, bgcolor: "rgba(11,19,32,0.7)" },
    uirevision: projection,
    geo: {
      projection:
        projection === "orthographic"
          ? { type: projection, rotation: { lon: center.lon, lat: center.lat }, scale }
          : { type: projection, scale },
      center: { lon: center.lon, lat: center.lat },
      showland: true,
      landcolor: "#24344d",
      showocean: true,
      oceancolor: "#0f2238",
      showcountries: true,
      countrycolor: "#5b6b82",
      coastlinecolor: "#8193ad",
      bgcolor: "#0b1320",
      lataxis: { showgrid: true, gridcolor: "#2b3b55" },
      lonaxis: { showgrid: true, gridcolor: "#2b3b55" },
    },
  } as Partial<Layout>;
}
