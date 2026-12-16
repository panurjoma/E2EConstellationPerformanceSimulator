import { useMemo, useState } from "react";

import { ApiError, type ApiClient } from "../api/client";
import type { PlanView, ValidationReport } from "../api/types";
import { activeEntries, scheduledCarriers } from "../planView/frame";
import { stepTimeUtc } from "../planView/format";
import type { Projection } from "../planView/traces";
import { usePlayback } from "../planView/usePlayback";
import { carrierIds, planEntries, scenarioCarriers } from "../study/carriers";
import { loadExampleStudy, readStudyFile, studyRequest, type StudyPart, type StudyParts } from "../study/study";
import { CarrierPanel } from "./CarrierPanel";
import { GlobeView } from "./GlobeView";
import { StepControl } from "./StepControl";
import { StudyLoader } from "./StudyLoader";
import { ValidationPanel } from "./ValidationPanel";

export interface PlanViewTabProps {
  client: ApiClient;
  examplesBaseUrl: string;
  fetchFn?: (input: string) => Promise<Response>;
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export function PlanViewTab({ client, examplesBaseUrl, fetchFn }: PlanViewTabProps) {
  const [parts, setParts] = useState<StudyParts>({});
  const [report, setReport] = useState<ValidationReport | null>(null);
  const [view, setView] = useState<PlanView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedCarrier, setSelectedCarrier] = useState<string | null>(null);
  const [projection, setProjection] = useState<Projection>("orthographic");

  const study = useMemo(() => studyRequest(parts), [parts]);
  const stepCount = view?.offsets_s.length ?? 0;
  const { state: playback, dispatch } = usePlayback(stepCount);
  const step = Math.min(playback.step, Math.max(stepCount - 1, 0));

  const carriers = useMemo(
    () => (study ? carrierIds({ scenario: study.scenario, plan: study.plan }) : view ? scheduledCarriers(view) : []),
    [study, view],
  );
  const entries = useMemo(() => (study ? planEntries(study.plan) : []), [study]);
  const configs = useMemo(() => (study ? scenarioCarriers(study.scenario) : []), [study]);
  const activeIndices = useMemo(() => new Set(view ? activeEntries(view, step).map((entry) => entry.entry_index) : []), [view, step]);

  const replaceParts = (next: StudyParts) => {
    setParts(next);
    setReport(null);
    setView(null);
    setError(null);
    dispatch({ type: "pause" });
    dispatch({ type: "seek", step: 0 });
  };

  const onFile = (part: StudyPart, file: File) => {
    readStudyFile(file).then(
      (loaded) => replaceParts({ ...parts, [part]: loaded }),
      (failure: unknown) => setError(messageOf(failure)),
    );
  };

  const onExample = () => {
    loadExampleStudy({ baseUrl: examplesBaseUrl, fetchFn }).then(replaceParts, (failure: unknown) => setError(messageOf(failure)));
  };

  const call = async (action: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (failure) {
      setError(messageOf(failure));
      if (failure instanceof ApiError && failure.validation) {
        setReport(failure.validation);
      }
    } finally {
      setBusy(false);
    }
  };

  const onValidate = () =>
    study &&
    call(async () => {
      setReport(await client.validate(study));
    });

  const onShowPlan = () =>
    study &&
    call(async () => {
      setView(await client.planView(study));
      dispatch({ type: "seek", step: 0 });
    });

  const epochUtc = typeof study?.time_base.epoch_utc === "string" ? study.time_base.epoch_utc : "";

  return (
    <div className="plan-view-tab">
      <StudyLoader parts={parts} onFile={onFile} onExample={onExample} />
      <div className="actions">
        <button type="button" onClick={onValidate} disabled={!study || busy}>
          Validate
        </button>
        <button type="button" onClick={onShowPlan} disabled={!study || busy}>
          Show plan view
        </button>
        {busy && <span className="muted">Working…</span>}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {report && <ValidationPanel report={report} />}
      {view && (
        <div className="plan-view">
          <div className="globe">
            <div className="globe-toolbar">
              <label>
                Projection{" "}
                <select value={projection} onChange={(event) => setProjection(event.target.value as Projection)}>
                  <option value="orthographic">Globe (orthographic)</option>
                  <option value="equirectangular">Flat map (equirectangular)</option>
                </select>
              </label>
            </div>
            <GlobeView view={view} step={step} selectedCarrier={selectedCarrier} carriers={carriers} projection={projection} />
            <StepControl
              state={{ ...playback, step }}
              stepCount={stepCount}
              offsetS={view.offsets_s[step] ?? 0}
              timeUtc={stepTimeUtc(epochUtc, view.offsets_s[step] ?? 0)}
              dispatch={dispatch}
            />
          </div>
          <CarrierPanel
            carriers={carriers}
            selected={selectedCarrier}
            onSelect={setSelectedCarrier}
            config={configs.find((config) => config.id === selectedCarrier) ?? null}
            entries={entries.filter((entry) => entry.carrierId === selectedCarrier)}
            activeEntryIndices={activeIndices}
          />
        </div>
      )}
    </div>
  );
}
