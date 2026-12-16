import { useMemo } from "react";

import type { JsonObject, Metric } from "../api/types";
import { MODCOD_LAYOUT, modcodLabels, modcodTraces } from "../kpi/modcod";
import { TIME_CHART_HEIGHT } from "../kpi/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface ModcodChartProps {
  fractions: Metric[] | null;
  scenario: JsonObject | null;
  carrierId: string | null;
}

/** MODCOD distribution of a carrier or terminal; the run mixes MODCOD tables, so it asks for a carrier. */
export function ModcodChart({ fractions, scenario, carrierId }: ModcodChartProps) {
  const data = useMemo(() => {
    if (!fractions) return null;
    return modcodTraces(fractions, scenario && carrierId ? modcodLabels(scenario, carrierId) : []);
  }, [fractions, scenario, carrierId]);
  return (
    <section className="panel modcod" aria-label="MODCOD distribution">
      {data ? <PlotlyChart data={data} layout={MODCOD_LAYOUT} label="MODCOD chart" height={TIME_CHART_HEIGHT} /> : <p className="muted">Select a carrier or terminal to see its MODCOD distribution.</p>}
    </section>
  );
}

