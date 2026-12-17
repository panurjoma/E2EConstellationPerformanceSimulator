import type { Data, Layout } from "plotly.js-dist-min";

import type { JsonObject, Metric } from "../api/types";
import { numberOrNull, objects, stringOr } from "../study/carriers";
import { seriesColor } from "./palette";

/** Labels of the MODCOD table of a carrier, from the scenario catalogue; empty when not found. */
export function modcodLabels(scenario: JsonObject, carrierId: string): string[] {
  const carrier = objects(scenario.carriers).find((item) => item.id === carrierId);
  const tableId = carrier ? stringOr(carrier.modcod_table_id, "") : "";
  const table = objects(scenario.modcod_tables).find((item) => item.id === tableId);
  if (!table) {
    return [];
  }
  const bits = Array.isArray(table.bits_per_symbol) ? table.bits_per_symbol : [];
  const sinr = Array.isArray(table.required_sinr_db) ? table.required_sinr_db : [];
  return bits.map((value, index) => {
    const required = numberOrNull(sinr[index]);
    return `${index}: ${numberOrNull(value) ?? "?"} b/sym${required === null ? "" : ` @ ${required} dB`}`;
  });
}

/** Bar per MODCOD of the share of served steps; labelled from the table when it matches, else by index. */
export function modcodTraces(fractions: Metric[], labels: string[]): Data[] {
  const names = labels.length === fractions.length ? labels : fractions.map((_, index) => `MODCOD ${index}`);
  return [
    {
      type: "bar",
      x: names,
      y: fractions.map((value) => (value === null ? null : value * 100)),
      marker: { color: "#669bbc" },
      hovertemplate: "%{x}: %{y:.1f} %<extra></extra>",
    },
  ];
}

export interface ModcodSeries {
  name: string;
  fractions: Metric[] | null;
  labels: string[];
}

/**
 * MODCOD bars of several scopes grouped per MODCOD, one colour per scope; null when no scope has a distribution. The
 * table labels are used when every labelled scope shares them, otherwise the indices.
 */
export function modcodComparisonTraces(series: ModcodSeries[]): Data[] | null {
  const shown = series.filter((item): item is ModcodSeries & { fractions: Metric[] } => item.fractions !== null);
  if (shown.length === 0) {
    return null;
  }
  const labelled = shown.map((item) => item.labels.join("|")).filter((key) => key !== "");
  const labels = new Set(labelled).size === 1 ? (shown.find((item) => item.labels.length > 0)?.labels ?? []) : [];
  if (shown.length === 1) {
    return modcodTraces((shown[0] as { fractions: Metric[] }).fractions, labels);
  }
  return shown.flatMap((item, index) =>
    modcodTraces(item.fractions, labels).map((trace) => ({ ...trace, name: item.name, marker: { color: seriesColor(index) } }) as Data),
  );
}

export const MODCOD_LAYOUT: Partial<Layout> = {
  title: { text: "MODCOD distribution" },
  barmode: "group",
  xaxis: { title: { text: "MODCOD (index: bits per symbol @ required SINR)" }, type: "category" },
  yaxis: { title: { text: "Served steps (%)" }, gridcolor: "#243247", rangemode: "tozero" },
  paper_bgcolor: "#0b1320",
  plot_bgcolor: "#0b1320",
  font: { color: "#e6edf3" },
  margin: { l: 60, r: 20, t: 40, b: 80 },
  autosize: true,
};
