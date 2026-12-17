import { useMemo, useState } from "react";

import type { AssetReport, AssetResource, RunSeries } from "../api/types";
import {
  capacityText,
  defaultMeasure,
  DISPLAY_UNITS,
  heatmapLayout,
  interfaceKey,
  interfaceLabel,
  interfaceTraces,
  RESOURCES,
  usedInterfaces,
  utilisationBars,
  utilisationHeatmap,
  utilisationLayout,
} from "../kpi/assets";
import { formatPercent } from "../kpi/format";
import { rowChartHeight, TIME_CHART_HEIGHT, timeLayout } from "../kpi/traces";
import { MultiSelect } from "./MultiSelect";
import { PlotlyChart } from "./PlotlyChart";

export interface AssetChartsProps {
  assets: AssetReport;
  series: RunSeries;
  markerOffsetS: number | null;
}

/**
 * Interface use of one resource: bars per interface, a heatmap over the steps and the selected interfaces against their
 * capacities. Utilisation is shown when every interface has a capacity, otherwise the used amount.
 */
export function AssetCharts({ assets, series, markerOffsetS }: AssetChartsProps) {
  const [resource, setResource] = useState<AssetResource>("power");
  const [selected, setSelected] = useState<string[] | null>(null);
  const used = useMemo(() => usedInterfaces(assets.interfaces, resource), [assets, resource]);
  const keys = useMemo(() => used.map(interfaceKey), [used]);
  const measure = useMemo(() => defaultMeasure(used), [used]);
  const unit = DISPLAY_UNITS[resource].unit;
  const bars = useMemo(() => utilisationBars(used, { measure }), [used, measure]);
  const barLayout = useMemo(() => utilisationLayout(resource, { measure }), [resource, measure]);
  const heatmap = useMemo(() => utilisationHeatmap(series.assets, keys, series.offsets_s, { measure }), [series, keys, measure]);
  const heatmapChartLayout = useMemo(
    () => heatmapLayout(timeLayout({ title: measure === "utilisation" ? `${resource} utilisation per step` : `${resource} use per step (${unit})`, yTitle: "", markerOffsetS })),
    [resource, measure, unit, markerOffsetS],
  );
  const current = useMemo(() => {
    const kept = (selected ?? []).filter((key) => keys.includes(key));
    return kept.length > 0 ? kept : keys.slice(0, 1);
  }, [selected, keys]);
  const records = used.filter((item) => current.includes(interfaceKey(item)));
  const stepSeries = useMemo(
    () => current.map((key) => series.assets.find((item) => interfaceKey(item) === key)).filter((item) => item !== undefined),
    [current, series.assets],
  );
  const detail = useMemo(() => interfaceTraces(stepSeries, series.offsets_s), [stepSeries, series.offsets_s]);
  const detailLayout = useMemo(
    () => timeLayout({ title: `Interface ${resource} use`, yTitle: unit, markerOffsetS }),
    [resource, unit, markerOffsetS],
  );

  return (
    <section className="panel assets" aria-label="Asset utilisation">
      <div className="globe-toolbar">
        <label>
          Resource{" "}
          <select value={resource} onChange={(event) => setResource(event.target.value as AssetResource)}>
            {RESOURCES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <span className="muted">
          {used.length} loaded interface{used.length === 1 ? "" : "s"} · dashed line: capacity
          {measure === "used" && used.length > 0 ? ` · used ${unit} shown: some interfaces have no capacity` : ""}
        </span>
      </div>
      {used.length === 0 ? (
        <p className="muted">No interface uses {resource} in this run.</p>
      ) : (
        <>
          <PlotlyChart data={bars} layout={barLayout} label="Utilisation bars" height={TIME_CHART_HEIGHT + 40} />
          <PlotlyChart data={heatmap} layout={heatmapChartLayout} label="Utilisation heatmap" height={rowChartHeight(keys.length)} />
          <MultiSelect
            label="Interfaces"
            options={used.map((item) => ({ value: interfaceKey(item), label: interfaceLabel(item) }))}
            selected={current}
            onChange={setSelected}
          />
          <ul className="muted interface-summaries" aria-label="Interface summary">
            {records.map((record) => (
              <li key={interfaceKey(record)}>
                {interfaceLabel(record)}: {capacityText(record)} · peak {formatPercent(record.utilisation_peak)} · over capacity{" "}
                {formatPercent(record.over_capacity_fraction)} of steps
              </li>
            ))}
          </ul>
          <PlotlyChart data={detail} layout={detailLayout} label="Interface use" height={TIME_CHART_HEIGHT} />
        </>
      )}
    </section>
  );
}
