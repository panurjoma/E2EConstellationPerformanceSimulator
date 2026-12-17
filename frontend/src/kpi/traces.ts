import type { Data, Layout, Shape } from "plotly.js-dist-min";

import type { Metric } from "../api/types";
import { seriesColor } from "./palette";
import type { RateSeries, ScopedTerminal } from "./scope";

export const REASON_COLORS: Record<string, string> = {
  OK: "#2ca02c",
  NO_PATH: "#d62728",
  FAULT: "#8e44ad",
  HOP_DOWN: "#ff7f0e",
  NO_MODCOD: "#f3a712",
  NOT_SCHEDULED: "#55606e",
};
const OTHER_REASON_COLOR = "#e4572e";

const AXIS = { gridcolor: "#243247", zerolinecolor: "#243247" };

/** Vertical line marking the shared playback step on a time chart. */
export function stepMarker(offsetS: number): Partial<Shape> {
  return { type: "line", xref: "x", yref: "paper", x0: offsetS, x1: offsetS, y0: 0, y1: 1, line: { color: "#f3a712", width: 2, dash: "dot" } };
}

/** Chart height in pixels of a time chart. */
export const TIME_CHART_HEIGHT = 300;

/** Height of a chart with one row per item (timeline, heatmap). */
export function rowChartHeight(rows: number): number {
  return 140 + 26 * rows;
}

/** Dark layout of a chart over the run offsets, with the step marker when a step is set. */
export function timeLayout({ title, yTitle, markerOffsetS }: { title: string; yTitle: string; markerOffsetS: number | null }): Partial<Layout> {
  return {
    title: { text: title },
    xaxis: { ...AXIS, title: { text: "Offset from epoch (s)" } },
    yaxis: { ...AXIS, title: { text: yTitle }, automargin: true },
    shapes: markerOffsetS === null ? [] : [stepMarker(markerOffsetS)],
    paper_bgcolor: "#0b1320",
    plot_bgcolor: "#0b1320",
    font: { color: "#e6edf3" },
    margin: { l: 60, r: 20, t: 40, b: 45 },
    legend: { orientation: "h" },
    autosize: true,
  };
}

function scaledSeries(values: Metric[], factor: number): (number | null)[] {
  return values.map((value) => (value === null ? null : value / factor));
}

/** Throughput, goodput and scheduled demand of the scope, in Mbps. */
export function rateTraces(offsetsS: number[], rates: RateSeries): Data[] {
  const line = (name: string, values: Metric[], style: Record<string, unknown>): Data => ({
    type: "scatter",
    mode: "lines",
    name,
    x: offsetsS,
    y: scaledSeries(values, 1e6),
    line: style,
  });
  return [
    line("Throughput", rates.throughput, { color: "#669bbc", width: 2 }),
    line("Goodput", rates.goodput, { color: "#a8c686", width: 2 }),
    line("Demand", rates.demand, { color: "#e6edf3", width: 1, dash: "dash" }),
  ];
}

/**
 * Rates of several scopes overlaid, one colour per scope: throughput solid, goodput dotted and demand dashed. A single
 * scope keeps the plain throughput, goodput and demand lines.
 */
export function scopeRateTraces(offsetsS: number[], scopes: { label: string; rates: RateSeries }[]): Data[] {
  if (scopes.length === 1) {
    return rateTraces(offsetsS, (scopes[0] as { rates: RateSeries }).rates);
  }
  return scopes.flatMap(({ label, rates }, index) => {
    const color = seriesColor(index);
    const line = (name: string, values: Metric[], style: Record<string, unknown>): Data => ({
      type: "scatter",
      mode: "lines",
      name: `${label} ${name}`,
      legendgroup: label,
      x: offsetsS,
      y: scaledSeries(values, 1e6),
      line: { color, ...style },
    });
    return [
      line("throughput", rates.throughput, { width: 2 }),
      line("goodput", rates.goodput, { width: 1, dash: "dot" }),
      line("demand", rates.demand, { width: 1, dash: "dash" }),
    ];
  });
}

export type TerminalMetric = "sinr_db" | "margin_db" | "delay_s";

export const TERMINAL_METRICS: Record<TerminalMetric, { title: string; yTitle: string; factor: number }> = {
  sinr_db: { title: "SINR per terminal", yTitle: "SINR (dB)", factor: 1 },
  margin_db: { title: "Link margin per terminal", yTitle: "Margin (dB)", factor: 1 },
  delay_s: { title: "One-way delay per terminal", yTitle: "Delay (ms)", factor: 1e-3 },
};

export function terminalName(terminal: ScopedTerminal): string {
  return `${terminal.series.terminal_id} (${terminal.carrierId})`;
}

/** One line per terminal of a link metric, only at its scheduled steps. */
export function terminalTraces(offsetsS: number[], terminals: ScopedTerminal[], metric: TerminalMetric): Data[] {
  const { factor } = TERMINAL_METRICS[metric];
  return terminals.map((terminal) => ({
    type: "scatter",
    mode: "lines+markers",
    name: terminalName(terminal),
    x: offsetsS,
    y: terminal.series[metric].map((value, step) => (terminal.series.scheduled[step] && value !== null ? value / factor : null)),
    marker: { size: 4 },
  }));
}

/** Timeline of the service reason per terminal and step, one marker trace per reason. */
export function servingTraces(offsetsS: number[], terminals: ScopedTerminal[]): Data[] {
  const reasons = [...new Set(terminals.flatMap((terminal) => terminal.series.reason))];
  return reasons.map((reason) => {
    const points = terminals.flatMap((terminal) =>
      terminal.series.reason.flatMap((value, step) => {
        if (value !== reason) return [];
        return [{ x: offsetsS[step] ?? step, y: terminalName(terminal) }];
      }),
    );
    return {
      type: "scatter",
      mode: "markers",
      name: reason,
      x: points.map((point) => point.x),
      y: points.map((point) => point.y),
      hovertemplate: `%{y} · %{x} s · ${reason}<extra></extra>`,
      marker: { symbol: "square", size: 9, color: REASON_COLORS[reason] ?? OTHER_REASON_COLOR },
    };
  });
}
