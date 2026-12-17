import type { Data, Layout } from "plotly.js-dist-min";

import type { AssetResource, AssetStepSeries, AssetUsageRecord, Metric } from "../api/types";
import { formatBps } from "./format";

export const RESOURCES: readonly AssetResource[] = ["power", "bandwidth", "throughput"];

export const RESOURCE_UNITS: Record<AssetResource, string> = { power: "W", bandwidth: "Hz", throughput: "bps" };

/** Unit the charts show each resource's used amount in, and the factor from the report's unit. */
export const DISPLAY_UNITS: Record<AssetResource, { unit: string; scale: number }> = {
  power: { unit: "W", scale: 1 },
  bandwidth: { unit: "MHz", scale: 1e-6 },
  throughput: { unit: "Mbps", scale: 1e-6 },
};

/** Charts show utilisation against capacity, or the used amount when an interface has no capacity. */
export type Measure = "utilisation" | "used";

const SERIES_COLORS = ["#669bbc", "#f3a712", "#2ca58d", "#b8b8ff", "#a8c686", "#8e44ad", "#17becf", "#e4572e"];

function hasCapacity(item: { capacity: Metric }): boolean {
  return item.capacity !== null && item.capacity > 0;
}

/** Utilisation when every interface has a capacity, otherwise the used amount, so no interface drops out. */
export function defaultMeasure(records: AssetUsageRecord[]): Measure {
  return records.every(hasCapacity) ? "utilisation" : "used";
}

function display(value: Metric, resource: AssetResource): number | null {
  return value === null ? null : value * DISPLAY_UNITS[resource].scale;
}

interface InterfaceId {
  node_kind: string;
  node_id: string | null;
  port: string | null;
  direction: string;
  resource: AssetResource;
}

/** Key of an interface and resource, shared by the summary records and the step series. */
export function interfaceKey(item: InterfaceId): string {
  return [item.node_kind, item.node_id ?? "", item.port ?? "", item.direction, item.resource].join("|");
}

export function interfaceLabel(item: InterfaceId): string {
  return `${item.node_id ?? item.node_kind} ${item.port ?? ""} ${item.direction}`.replace(/\s+/g, " ").trim();
}

/** Interfaces of the resource that carry load, busiest (peak utilisation, then peak use) first. */
export function usedInterfaces(records: AssetUsageRecord[], resource: AssetResource): AssetUsageRecord[] {
  return records
    .filter((record) => record.resource === resource && (record.used_peak ?? 0) > 0)
    .sort((a, b) => (b.utilisation_peak ?? -1) - (a.utilisation_peak ?? -1) || (b.used_peak ?? 0) - (a.used_peak ?? 0));
}

function percent(value: Metric): number | null {
  return value === null ? null : value * 100;
}

/** Mean and peak bars per interface: utilisation in % (interfaces without a capacity have no bar) or the used amount. */
export function utilisationBars(records: AssetUsageRecord[], { measure = "utilisation" }: { measure?: Measure } = {}): Data[] {
  const labels = records.map(interfaceLabel);
  const [mean, peak] =
    measure === "utilisation"
      ? [records.map((record) => percent(record.utilisation_mean)), records.map((record) => percent(record.utilisation_peak))]
      : [records.map((record) => display(record.used_mean, record.resource)), records.map((record) => display(record.used_peak, record.resource))];
  return [
    { type: "bar", name: "Mean", x: labels, y: mean, marker: { color: "#669bbc" } },
    { type: "bar", name: "Peak", x: labels, y: peak, marker: { color: "#e4572e" } },
  ];
}

/** Bar layout; utilisation has a dashed line at the 100 % capacity limit. */
export function utilisationLayout(resource: AssetResource, { measure = "utilisation" }: { measure?: Measure } = {}): Partial<Layout> {
  const utilisation = measure === "utilisation";
  return {
    title: { text: utilisation ? `Interface ${resource} utilisation` : `Interface ${resource} use` },
    barmode: "group",
    xaxis: { type: "category", automargin: true },
    yaxis: {
      title: { text: utilisation ? "Utilisation (%)" : `Used (${DISPLAY_UNITS[resource].unit})` },
      gridcolor: "#243247",
      rangemode: "tozero",
    },
    shapes: utilisation ? [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 100, y1: 100, line: { color: "#d62728", dash: "dash", width: 1 } }] : [],
    paper_bgcolor: "#0b1320",
    plot_bgcolor: "#0b1320",
    font: { color: "#e6edf3" },
    margin: { l: 60, r: 20, t: 40, b: 90 },
    legend: { orientation: "h" },
    autosize: true,
  };
}

/**
 * Per interface (rows) and step (columns): utilisation in % of the series with a capacity, or the used amount of every
 * series.
 */
export function utilisationHeatmap(
  series: AssetStepSeries[],
  keys: string[],
  offsetsS: number[],
  { measure = "utilisation" }: { measure?: Measure } = {},
): Data[] {
  const utilisation = measure === "utilisation";
  const rows = keys
    .map((key) => series.find((item) => interfaceKey(item) === key))
    .filter((item): item is AssetStepSeries => item !== undefined && (!utilisation || hasCapacity(item)));
  const unit = rows[0] ? DISPLAY_UNITS[rows[0].resource].unit : "";
  const scale = utilisation ? { zmin: 0, zmax: 100 } : { zmin: 0 };
  return [
    {
      type: "heatmap",
      x: offsetsS,
      y: rows.map(interfaceLabel),
      z: rows.map((row) =>
        row.used.map((value) => (value === null ? null : utilisation ? (value / (row.capacity as number)) * 100 : display(value, row.resource))),
      ),
      ...scale,
      colorscale: "YlOrRd",
      reversescale: true,
      colorbar: { title: { text: utilisation ? "%" : unit } },
      hovertemplate: `%{y} · %{x} s · %{z:.1f} ${utilisation ? "%" : unit}<extra></extra>`,
    },
  ];
}

/** Heatmap layout listing the rows top-down, busiest interface first. */
export function heatmapLayout(layout: Partial<Layout>): Partial<Layout> {
  return { ...layout, yaxis: { ...layout.yaxis, autorange: "reversed" } };
}

/** Used amount of each interface over the steps, in its display unit, with its capacity as a dashed line of the same colour. */
export function interfaceTraces(series: AssetStepSeries[], offsetsS: number[]): Data[] {
  return series.flatMap((item, index) => {
    const color = SERIES_COLORS[index % SERIES_COLORS.length] as string;
    const label = interfaceLabel(item);
    const used: Data = {
      type: "scatter",
      mode: "lines+markers",
      name: `${label} used`,
      x: offsetsS,
      y: item.used.map((value) => display(value, item.resource)),
      line: { color },
    };
    if (item.capacity === null) {
      return [used];
    }
    const capacity = display(item.capacity, item.resource);
    return [used, { type: "scatter", mode: "lines", name: `${label} capacity`, x: offsetsS, y: offsetsS.map(() => capacity), line: { color, dash: "dash" } } as Data];
  });
}

/** Short description of a record's capacity, in the resource's display unit. */
export function capacityText(record: AssetUsageRecord): string {
  if (record.capacity === null) return "no capacity limit";
  if (record.resource === "throughput") return formatBps(record.capacity);
  return `${display(record.capacity, record.resource) as number} ${DISPLAY_UNITS[record.resource].unit}`;
}
