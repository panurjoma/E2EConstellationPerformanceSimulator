import type { Data, Layout } from "plotly.js-dist-min";

import type { AssetResource, AssetStepSeries, AssetUsageRecord, Metric } from "../api/types";
import { formatBps } from "./format";

export const RESOURCES: readonly AssetResource[] = ["power", "bandwidth", "throughput"];

export const RESOURCE_UNITS: Record<AssetResource, string> = { power: "W", bandwidth: "Hz", throughput: "bps" };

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

/** Mean and peak utilisation bars per interface; interfaces without a capacity have no bar. */
export function utilisationBars(records: AssetUsageRecord[]): Data[] {
  const labels = records.map(interfaceLabel);
  return [
    { type: "bar", name: "Mean", x: labels, y: records.map((record) => percent(record.utilisation_mean)), marker: { color: "#669bbc" } },
    { type: "bar", name: "Peak", x: labels, y: records.map((record) => percent(record.utilisation_peak)), marker: { color: "#e4572e" } },
  ];
}

/** Bar layout with a dashed line at the 100 % capacity limit. */
export function utilisationLayout(resource: AssetResource): Partial<Layout> {
  return {
    title: { text: `Interface ${resource} utilisation` },
    barmode: "group",
    xaxis: { type: "category", automargin: true },
    yaxis: { title: { text: "Utilisation (%)" }, gridcolor: "#243247", rangemode: "tozero" },
    shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 100, y1: 100, line: { color: "#d62728", dash: "dash", width: 1 } }],
    paper_bgcolor: "#0b1320",
    plot_bgcolor: "#0b1320",
    font: { color: "#e6edf3" },
    margin: { l: 60, r: 20, t: 40, b: 90 },
    legend: { orientation: "h" },
    autosize: true,
  };
}

/** Utilisation in % per interface (rows) and step (columns) of the series with a capacity. */
export function utilisationHeatmap(series: AssetStepSeries[], keys: string[], offsetsS: number[]): Data[] {
  const rows = keys
    .map((key) => series.find((item) => interfaceKey(item) === key))
    .filter((item): item is AssetStepSeries => item !== undefined && item.capacity !== null && item.capacity > 0);
  return [
    {
      type: "heatmap",
      x: offsetsS,
      y: rows.map(interfaceLabel),
      z: rows.map((row) => row.used.map((value) => (value === null ? null : (value / (row.capacity as number)) * 100))),
      zmin: 0,
      zmax: 100,
      colorscale: "YlOrRd",
      reversescale: true,
      colorbar: { title: { text: "%" } },
      hovertemplate: "%{y} · %{x} s · %{z:.1f} %<extra></extra>",
    },
  ];
}

/** Heatmap layout listing the rows top-down, busiest interface first. */
export function heatmapLayout(layout: Partial<Layout>): Partial<Layout> {
  return { ...layout, yaxis: { ...layout.yaxis, autorange: "reversed" } };
}

/** Used amount over the steps with the capacity as a dashed line. */
export function interfaceTraces(series: AssetStepSeries, offsetsS: number[]): Data[] {
  const unit = RESOURCE_UNITS[series.resource];
  const traces: Data[] = [{ type: "scatter", mode: "lines+markers", name: `Used (${unit})`, x: offsetsS, y: series.used, line: { color: "#669bbc" } }];
  if (series.capacity !== null) {
    traces.push({
      type: "scatter",
      mode: "lines",
      name: "Capacity",
      x: offsetsS,
      y: offsetsS.map(() => series.capacity),
      line: { color: "#d62728", dash: "dash" },
    });
  }
  return traces;
}

/** Short description of a record's capacity, in the resource's unit. */
export function capacityText(record: AssetUsageRecord): string {
  if (record.capacity === null) return "no capacity limit";
  return record.resource === "throughput" ? formatBps(record.capacity) : `${record.capacity} ${RESOURCE_UNITS[record.resource]}`;
}
