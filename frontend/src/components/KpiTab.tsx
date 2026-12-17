import { useMemo, useState } from "react";

import type { ApiClient } from "../api/client";
import { stepTimeUtc } from "../planView/format";
import { keptScopes, RUN_SCOPE, type Scope, scopeCarrier, scopeKey, scopeLabel, scopeOptions, scopeRecord, toggleScope } from "../kpi/scope";
import type { StudySession } from "../study/useStudySession";
import { AssetCharts } from "./AssetCharts";
import { callApi } from "./callApi";
import { KpiCards } from "./KpiCards";
import { KpiComparison } from "./KpiComparison";
import { KpiSeriesCharts } from "./KpiSeriesCharts";
import { KpiTables } from "./KpiTables";
import { ModcodChart } from "./ModcodChart";
import { MultiSelect } from "./MultiSelect";
import { StepControl } from "./StepControl";
import { ValidationPanel } from "./ValidationPanel";

export interface KpiTabProps {
  client: ApiClient;
  session: StudySession;
}

/**
 * Runs the shared study and shows its KPIs for the run or any selection of carriers and terminals, following the shared
 * step. Several scopes are compared side by side and overlaid on the charts.
 */
export function KpiTab({ client, session }: KpiTabProps) {
  const { study, playback, dispatchPlayback } = session;
  const { run, report } = session.session;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selection, setSelection] = useState<Scope[]>([RUN_SCOPE]);

  const options = useMemo(() => (run ? scopeOptions(run.kpis) : []), [run]);
  const scopes = useMemo(() => keptScopes(selection, options), [selection, options]);
  const selected = useMemo(
    () =>
      run
        ? scopes.flatMap((scope) => {
            const record = scopeRecord(run.kpis, scope);
            return record ? [{ scope, record, title: scopeLabel(scope) }] : [];
          })
        : [],
    [run, scopes],
  );
  const only = selected.length === 1 ? selected[0] : undefined;
  const modcodScopes = useMemo(
    () => selected.map((item) => ({ name: item.title, fractions: item.record.modcod_fraction, carrierId: scopeCarrier(item.scope) })),
    [selected],
  );
  const onScope = (scope: Scope) => setSelection(toggleScope(scopes, scope));
  const onScopeKeys = (keys: string[]) => {
    const current = scopes.map(scopeKey);
    const changed = [...keys.filter((key) => !current.includes(key)), ...current.filter((key) => !keys.includes(key))][0];
    const option = options.find((item) => item.key === changed);
    if (option) onScope(option.scope);
  };
  const offsets = run?.series.offsets_s ?? [];
  const markerOffsetS = offsets[playback.step] ?? null;
  const epochUtc = typeof study?.time_base.epoch_utc === "string" ? study.time_base.epoch_utc : "";

  const onRun = () =>
    study &&
    callApi(
      async () => {
        session.setRun(await client.run(study));
      },
      { setBusy, setError, setReport: session.setReport },
    );

  if (!study) {
    return <p className="muted">Load a study in the Scenario and plan tab first; the KPI dashboards run that study.</p>;
  }

  return (
    <div className="kpi-tab">
      <div className="actions">
        <button type="button" onClick={onRun} disabled={busy}>
          {run ? "Run again" : "Run"}
        </button>
        {busy && <span className="muted">Running…</span>}
        {run && (
          <MultiSelect
            label="Scope"
            options={options.map((option) => ({ value: option.key, label: option.label }))}
            selected={scopes.map(scopeKey)}
            onChange={onScopeKeys}
          />
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!run && report && !report.valid && <ValidationPanel report={report} />}
      {!run && !error && <p className="muted">Run the study to compute its KPIs.</p>}
      {run && selected.length > 0 && (
        <>
          {run.kpis.validation && <ValidationPanel report={run.kpis.validation} />}
          <StepControl
            state={playback}
            stepCount={offsets.length}
            offsetS={markerOffsetS ?? 0}
            timeUtc={stepTimeUtc(epochUtc, markerOffsetS ?? 0)}
            dispatch={dispatchPlayback}
          />
          <div className="kpi-layout">
            {only ? (
              <KpiCards record={only.record} title={only.title} />
            ) : (
              <KpiComparison titles={selected.map((item) => item.title)} records={selected.map((item) => item.record)} />
            )}
            <ModcodChart scopes={modcodScopes} scenario={study.scenario} />
          </div>
          <KpiSeriesCharts series={run.series} scopes={scopes} markerOffsetS={markerOffsetS} />
          <KpiTables report={run.kpis} selected={scopes} onSelect={onScope} />
          {run.kpis.assets && <AssetCharts assets={run.kpis.assets} series={run.series} markerOffsetS={markerOffsetS} />}
        </>
      )}
    </div>
  );
}
