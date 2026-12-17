import { useMemo } from "react";

import type { RunSeries } from "../api/types";
import { type Scope, scopeLabel, scopeRates, selectionTerminals } from "../kpi/scope";
import { rowChartHeight, scopeRateTraces, servingTraces, TERMINAL_METRICS, TIME_CHART_HEIGHT, type TerminalMetric, terminalTraces, timeLayout } from "../kpi/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface KpiSeriesChartsProps {
  series: RunSeries;
  scopes: Scope[];
  /** Offset of the shared step, marked on every chart. */
  markerOffsetS: number | null;
}

const METRICS: TerminalMetric[] = ["sinr_db", "margin_db", "delay_s"];

/** Per-step charts of the selected scopes: rates overlaid per scope, service timeline and link metrics of their terminals. */
export function KpiSeriesCharts({ series, scopes, markerOffsetS }: KpiSeriesChartsProps) {
  const offsets = series.offsets_s;
  const terminals = useMemo(() => selectionTerminals(series, scopes), [series, scopes]);
  const rates = useMemo(
    () => scopeRateTraces(offsets, scopes.map((scope) => ({ label: scopeLabel(scope), rates: scopeRates(series, scope) }))),
    [offsets, series, scopes],
  );
  const serving = useMemo(() => servingTraces(offsets, terminals), [offsets, terminals]);
  const metrics = useMemo(() => METRICS.map((metric) => terminalTraces(offsets, terminals, metric)), [offsets, terminals]);
  const layouts = useMemo(
    () => ({
      rates: timeLayout({ title: "Throughput, goodput and demand", yTitle: "Mbps", markerOffsetS }),
      serving: timeLayout({ title: "Service reason", yTitle: "", markerOffsetS }),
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
