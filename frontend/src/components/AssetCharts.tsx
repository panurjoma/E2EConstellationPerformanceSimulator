import { useMemo, useState } from "react";

import type { AssetReport, AssetResource, RunSeries } from "../api/types";
import { capacityText, heatmapLayout, interfaceKey, interfaceLabel, interfaceTraces, RESOURCES, usedInterfaces, utilisationBars, utilisationHeatmap, utilisationLayout } from "../kpi/assets";
import { formatPercent } from "../kpi/format";
import { rowChartHeight, TIME_CHART_HEIGHT, timeLayout } from "../kpi/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface AssetChartsProps {
  assets: AssetReport;
  series: RunSeries;
  markerOffsetS: number | null;
}

/** Interface utilisation of one resource: bars per interface, a heatmap over the steps and one interface against its capacity. */
export function AssetCharts({ assets, series, markerOffsetS }: AssetChartsProps) {
  const [resource, setResource] = useState<AssetResource>("power");
  const [selected, setSelected] = useState<string | null>(null);
  const used = useMemo(() => usedInterfaces(assets.interfaces, resource), [assets, resource]);
  const keys = useMemo(() => used.map(interfaceKey), [used]);
  const bars = useMemo(() => utilisationBars(used), [used]);
  const barLayout = useMemo(() => utilisationLayout(resource), [resource]);
  const heatmap = useMemo(() => utilisationHeatmap(series.assets, keys, series.offsets_s), [series, keys]);
  const heatmapChartLayout = useMemo(
    () => heatmapLayout(timeLayout({ title: `${resource} utilisation per step`, yTitle: "", markerOffsetS })),
    [resource, markerOffsetS],
  );
  const current = keys.includes(selected ?? "") ? selected : (keys[0] ?? null);
  const record = used.find((item) => interfaceKey(item) === current) ?? null;
  const stepSeries = series.assets.find((item) => interfaceKey(item) === current) ?? null;
  const detail = useMemo(() => (stepSeries ? interfaceTraces(stepSeries, series.offsets_s) : []), [stepSeries, series.offsets_s]);
  const detailLayout = useMemo(
    () => timeLayout({ title: record ? `${interfaceLabel(record)} ${resource}` : "", yTitle: resource, markerOffsetS }),
    [record, resource, markerOffsetS],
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
        <span className="muted">{used.length} loaded interface{used.length === 1 ? "" : "s"} · dashed line: capacity</span>
      </div>
      {used.length === 0 ? (
        <p className="muted">No interface uses {resource} in this run.</p>
      ) : (
        <>
          <PlotlyChart data={bars} layout={barLayout} label="Utilisation bars" height={TIME_CHART_HEIGHT + 40} />
          <PlotlyChart data={heatmap} layout={heatmapChartLayout} label="Utilisation heatmap" height={rowChartHeight(keys.length)} />
          <label>
            Interface{" "}
            <select value={current ?? ""} onChange={(event) => setSelected(event.target.value)}>
              {used.map((item) => (
                <option key={interfaceKey(item)} value={interfaceKey(item)}>
                  {interfaceLabel(item)}
                </option>
              ))}
            </select>
          </label>
          {record && (
            <p className="muted" aria-label="Interface summary">
              {capacityText(record)} · peak {formatPercent(record.utilisation_peak)} · over capacity {formatPercent(record.over_capacity_fraction)} of steps
            </p>
          )}
          <PlotlyChart data={detail} layout={detailLayout} label="Interface use" height={TIME_CHART_HEIGHT} />
        </>
      )}
    </section>
  );
}
