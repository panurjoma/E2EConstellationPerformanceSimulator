import type { Data, Layout } from "plotly.js-dist-min";

import type { LinkTechnology, NodeTrack, PlanView } from "../api/types";
import { type GeoPoint, positionAt } from "./frame";
import { breakAtAntimeridian } from "./geo";
import { hopSegments, nodeKinds, rfBeam, withAlpha } from "./hops";

// No red in the palette: red marks the selected carrier.
export const CARRIER_COLORS = ["#2ca58d", "#29335c", "#f3a712", "#669bbc", "#a8c686", "#8e44ad", "#17becf", "#b8b8ff"];
export const SELECTED_CARRIER_COLOR = "#ff2d2d";

const KIND_STYLE: Record<NodeTrack["kind"], { name: string; symbol: string; color: string; size: number }> = {
  satellite: { name: "Satellites", symbol: "diamond", color: "#1f77b4", size: 9 },
  gateway: { name: "Gateways", symbol: "square", color: "#2ca02c", size: 9 },
  user_terminal: { name: "User terminals", symbol: "circle", color: "#ff7f0e", size: 8 },
};

export function carrierColor(carrierId: string, carriers: string[]): string {
  const index = Math.max(carriers.indexOf(carrierId), 0);
  return CARRIER_COLORS[index % CARRIER_COLORS.length] as string;
}

/** Colour of a carrier's hops: its own with no selection, red when it is the selected carrier, null (hidden) otherwise. */
export function hopColor(carrierId: string, { selectedCarrier, carriers }: { selectedCarrier: string | null; carriers: string[] }): string | null {
  if (selectedCarrier === null) {
    return carrierColor(carrierId, carriers);
  }
  return carrierId === selectedCarrier ? SELECTED_CARRIER_COLOR : null;
}

/** One marker trace per node kind with the positions at ``step``; only the given ``satellites`` when set. */
export function nodeTraces(view: PlanView, step: number, { satellites = null }: { satellites?: Set<string> | null } = {}): Data[] {
  return (Object.keys(KIND_STYLE) as NodeTrack["kind"][]).flatMap((kind) => {
    const style = KIND_STYLE[kind];
    const placed = view.nodes
      .filter((track) => track.kind === kind && (kind !== "satellite" || satellites === null || satellites.has(track.node_id)))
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

const ORBIT_LINE = { color: "rgba(160, 190, 230, 0.35)", width: 1 };

/** One faint line per orbit ring of the ``satellites``, broken where it crosses the antimeridian; one legend entry. */
export function orbitTraces(view: PlanView, satellites: Set<string>): Data[] {
  const rings = view.nodes.filter((track) => track.orbit && satellites.has(track.node_id));
  return rings.map((track, index) => {
    const orbit = track.orbit as NonNullable<NodeTrack["orbit"]>;
    const { lat, lon } = breakAtAntimeridian(orbit.lat_deg.map((value, sample) => ({ lat: value, lon: orbit.lon_deg[sample] as number })));
    return {
      type: "scattergeo",
      mode: "lines",
      name: "Orbits",
      legendgroup: "orbits",
      showlegend: index === 0,
      lat,
      lon,
      hoverinfo: "skip",
      line: ORBIT_LINE,
    } as Data;
  });
}

function technologyName(technology: LinkTechnology): string {
  return technology === "rf" ? "RF" : "optical";
}

/**
 * Hops of the paths active at ``step``: an optical hop is one thin laser line; an RF hop is a translucent wedge from the
 * satellite sub-point to its footprint around the ground end. Backups are dashed; with a selected carrier only its hops are
 * drawn, in red. One legend entry per carrier, role and technology.
 */
export function hopTraces(
  view: PlanView,
  { step, selectedCarrier, carriers }: { step: number; selectedCarrier: string | null; carriers: string[] },
): Data[] {
  const kinds = nodeKinds(view);
  const legend = new Set<string>();
  return hopSegments(view, step).flatMap((segment): Data[] => {
    const color = hopColor(segment.carrierId, { selectedCarrier, carriers });
    if (color === null) {
      return [];
    }
    const role = segment.rank === 0 ? "primary" : "backup";
    const group = `${segment.carrierId} ${role} ${technologyName(segment.technology)}`;
    const showlegend = !legend.has(group);
    legend.add(group);
    const dash = segment.rank === 0 ? "solid" : "dash";
    const common = {
      type: "scattergeo",
      mode: "lines",
      name: group,
      legendgroup: group,
      showlegend,
      hoverinfo: "text",
    };
    const beam = rfBeam(segment, kinds);
    if (!beam) {
      return [{
        ...common,
        lat: [segment.from.lat, segment.to.lat],
        lon: [segment.from.lon, segment.to.lon],
        text: [segment.label, segment.label],
        line: { color, width: 1.5, dash },
      } as Data];
    }
    return [{
      ...common,
      lat: beam.wedge.map((point) => point.lat),
      lon: beam.wedge.map((point) => point.lon),
      text: beam.wedge.map(() => segment.label),
      fill: "toself",
      fillcolor: withAlpha(color, 0.25),
      line: { color, width: 1, dash },
    } as Data];
  });
}

/** Equirectangular flat map centred on ``center`` and zoomed by ``scale``. */
export function flatMapLayout({ center, scale = 1 }: { center: { lat: number; lon: number }; scale?: number }): Partial<Layout> {
  return {
    margin: { l: 0, r: 0, t: 0, b: 0 },
    paper_bgcolor: "#0b1320",
    font: { color: "#e6edf3" },
    showlegend: true,
    legend: { x: 0, y: 1, bgcolor: "rgba(11,19,32,0.7)" },
    uirevision: "flat",
    geo: {
      projection: { type: "equirectangular", scale },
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
