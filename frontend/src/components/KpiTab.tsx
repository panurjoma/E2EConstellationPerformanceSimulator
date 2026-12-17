import { useMemo, useState } from "react";

import type { ApiClient } from "../api/client";
import { stepTimeUtc } from "../planView/format";
import { RUN_SCOPE, type Scope, scopeCarrier, scopeKey, scopeLabel, scopeOptions, scopeRecord } from "../kpi/scope";
import type { StudySession } from "../study/useStudySession";
import { AssetCharts } from "./AssetCharts";
import { callApi } from "./callApi";
import { KpiCards } from "./KpiCards";
import { KpiSeriesCharts } from "./KpiSeriesCharts";
import { KpiTables } from "./KpiTables";
import { ModcodChart } from "./ModcodChart";
import { StepControl } from "./StepControl";
import { ValidationPanel } from "./ValidationPanel";

export interface KpiTabProps {
  client: ApiClient;
  session: StudySession;
}

/** Runs the shared study and shows its KPIs for the run, a carrier or a terminal, following the shared step. */
export function KpiTab({ client, session }: KpiTabProps) {
  const { study, playback, dispatchPlayback } = session;
  const { run, report } = session.session;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scope, setScope] = useState<Scope>(RUN_SCOPE);

  const options = useMemo(() => (run ? scopeOptions(run.kpis) : []), [run]);
  const current = options.some((option) => option.key === scopeKey(scope)) ? scope : RUN_SCOPE;
  const record = run ? scopeRecord(run.kpis, current) : null;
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
          <label>
            Scope{" "}
            <select value={scopeKey(current)} onChange={(event) => setScope(options.find((option) => option.key === event.target.value)?.scope ?? RUN_SCOPE)}>
              {options.map((option) => (
                <option key={option.key} value={option.key}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!run && report && !report.valid && <ValidationPanel report={report} />}
      {!run && !error && <p className="muted">Run the study to compute its KPIs.</p>}
      {run && record && (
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
            <KpiCards record={record} title={scopeLabel(current)} />
            <ModcodChart fractions={record.modcod_fraction} scenario={study.scenario} carrierId={scopeCarrier(current)} />
          </div>
          <KpiSeriesCharts series={run.series} scope={current} markerOffsetS={markerOffsetS} />
          <KpiTables report={run.kpis} selected={current} onSelect={setScope} />
          {run.kpis.assets && <AssetCharts assets={run.kpis.assets} series={run.series} markerOffsetS={markerOffsetS} />}
        </>
      )}
    </div>
  );
}
