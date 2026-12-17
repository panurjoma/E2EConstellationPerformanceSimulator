import { useMemo } from "react";

import type { JsonObject, Metric } from "../api/types";
import { MODCOD_LAYOUT, modcodComparisonTraces, modcodLabels } from "../kpi/modcod";
import { TIME_CHART_HEIGHT } from "../kpi/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface ModcodScope {
  name: string;
  fractions: Metric[] | null;
  carrierId: string | null;
}

export interface ModcodChartProps {
  scopes: ModcodScope[];
  scenario: JsonObject | null;
}

/** MODCOD distribution of the selected carriers or terminals, grouped per MODCOD; the run mixes tables, so it has none. */
export function ModcodChart({ scopes, scenario }: ModcodChartProps) {
  const data = useMemo(
    () =>
      modcodComparisonTraces(
        scopes.map((scope) => ({
          name: scope.name,
          fractions: scope.fractions,
          labels: scenario && scope.carrierId ? modcodLabels(scenario, scope.carrierId) : [],
        })),
      ),
    [scopes, scenario],
  );
  return (
    <section className="panel modcod" aria-label="MODCOD distribution">
      {data ? <PlotlyChart data={data} layout={MODCOD_LAYOUT} label="MODCOD chart" height={TIME_CHART_HEIGHT} /> : <p className="muted">Select a carrier or terminal to see its MODCOD distribution.</p>}
    </section>
  );
}
