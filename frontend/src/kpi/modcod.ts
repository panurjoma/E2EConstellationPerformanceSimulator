import type { Data, Layout } from "plotly.js-dist-min";

import type { JsonObject, Metric } from "../api/types";
import { numberOrNull, objects, stringOr } from "../study/carriers";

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

export const MODCOD_LAYOUT: Partial<Layout> = {
  title: { text: "MODCOD distribution" },
  xaxis: { title: { text: "MODCOD (index: bits per symbol @ required SINR)" }, type: "category" },
  yaxis: { title: { text: "Served steps (%)" }, gridcolor: "#243247", rangemode: "tozero" },
  paper_bgcolor: "#0b1320",
  plot_bgcolor: "#0b1320",
  font: { color: "#e6edf3" },
  margin: { l: 60, r: 20, t: 40, b: 80 },
  autosize: true,
};
