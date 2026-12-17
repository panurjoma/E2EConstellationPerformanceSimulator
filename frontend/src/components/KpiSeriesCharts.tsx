import { useMemo } from "react";

import type { RunSeries } from "../api/types";
import { type Scope, scopeRates, scopeTerminals } from "../kpi/scope";
import { rateTraces, rowChartHeight, servingTraces, TERMINAL_METRICS, TIME_CHART_HEIGHT, type TerminalMetric, terminalTraces, timeLayout } from "../kpi/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface KpiSeriesChartsProps {
  series: RunSeries;
  scope: Scope;
  /** Offset of the shared step, marked on every chart. */
  markerOffsetS: number | null;
}

const METRICS: TerminalMetric[] = ["sinr_db", "margin_db", "delay_s"];

/** Per-step charts of the scope: rates, service timeline and the link metrics of its terminals. */
export function KpiSeriesCharts({ series, scope, markerOffsetS }: KpiSeriesChartsProps) {
  const offsets = series.offsets_s;
  const terminals = useMemo(() => scopeTerminals(series, scope), [series, scope]);
  const rates = useMemo(() => rateTraces(offsets, scopeRates(series, scope)), [offsets, series, scope]);
  const serving = useMemo(() => servingTraces(offsets, terminals), [offsets, terminals]);
  const metrics = useMemo(() => METRICS.map((metric) => terminalTraces(offsets, terminals, metric)), [offsets, terminals]);
  const layouts = useMemo(
    () => ({
      rates: timeLayout({ title: "Throughput, goodput and demand", yTitle: "Mbps", markerOffsetS }),
      serving: timeLayout({ title: "Service reason and serving path", yTitle: "", markerOffsetS }),
      metrics: METRICS.map((metric) => timeLayout({ title: TERMINAL_METRICS[metric].title, yTitle: TERMINAL_METRICS[metric].yTitle, markerOffsetS })),
    }),
    [markerOffsetS],
  );
  return (
    <section className="panel kpi-series" aria-label="KPI time series">
      <PlotlyChart data={rates} layout={layouts.rates} label="Throughput chart" height={TIME_CHART_HEIGHT} />
      <PlotlyChart data={serving} layout={layouts.serving} label="Service timeline" height={rowChartHeight(terminals.length)} />
      {METRICS.map((metric, index) => (
        <PlotlyChart key={metric} data={metrics[index] ?? []} layout={layouts.metrics[index] ?? {}} label={TERMINAL_METRICS[metric].title} height={TIME_CHART_HEIGHT} />
      ))}
    </section>
  );
}
