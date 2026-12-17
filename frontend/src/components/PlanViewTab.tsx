import { useMemo, useState } from "react";

import type { ApiClient } from "../api/client";
import { callApi, messageOf } from "./callApi";
import { activeEntries, scheduledCarriers } from "../planView/frame";
import { stepTimeUtc } from "../planView/format";
import { type SatelliteFilter, visibleSatellites } from "../planView/hops";
import { linkRows } from "../planView/links";
import { carrierIds, planEntries, scenarioCarriers } from "../study/carriers";
import { orbitalPlanes } from "../study/constellation";
import { loadExampleStudy, readStudyFile, type StudyPart } from "../study/study";
import type { StudySession } from "../study/useStudySession";
import { CarrierPanel } from "./CarrierPanel";
import { FlatMapView } from "./FlatMapView";
import { Globe3D } from "./Globe3D";
import { StepControl } from "./StepControl";
import { StudyLoader } from "./StudyLoader";
import { ValidationPanel } from "./ValidationPanel";

export interface PlanViewTabProps {
  client: ApiClient;
  session: StudySession;
  examplesBaseUrl: string;
  fetchFn?: (input: string) => Promise<Response>;
}

export type SceneMode = "globe" | "flat";

export function PlanViewTab({ client, session, examplesBaseUrl, fetchFn }: PlanViewTabProps) {
  const { study, playback, dispatchPlayback: dispatch } = session;
  const { parts, report, view } = session.session;
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedCarrier, setSelectedCarrier] = useState<string | null>(null);
  const [mode, setMode] = useState<SceneMode>("globe");
  const [showOrbits, setShowOrbits] = useState(true);
  const [satelliteFilter, setSatelliteFilter] = useState<SatelliteFilter>("all");

  const stepCount = view?.offsets_s.length ?? 0;
  const step = playback.step;

  const carriers = useMemo(
    () => (study ? carrierIds({ scenario: study.scenario, plan: study.plan }) : view ? scheduledCarriers(view) : []),
    [study, view],
  );
  const entries = useMemo(() => (study ? planEntries(study.plan) : []), [study]);
  const configs = useMemo(() => (study ? scenarioCarriers(study.scenario) : []), [study]);
  const planes = useMemo(() => (study ? orbitalPlanes(study.scenario) : []), [study]);
  const links = useMemo(() => (view ? linkRows(view, { carrierId: selectedCarrier }) : []), [view, selectedCarrier]);
  const satellites = useMemo(
    () => (view ? visibleSatellites(view, { step, filter: satelliteFilter, carrierId: selectedCarrier }) : new Set<string>()),
    [view, step, satelliteFilter, selectedCarrier],
  );
  const activeIndices = useMemo(() => new Set(view ? activeEntries(view, step).map((entry) => entry.entry_index) : []), [view, step]);

  const replaceParts = (next: typeof parts) => {
    session.replace(next);
    setError(null);
  };

  const onFile = (part: StudyPart, file: File) => {
    readStudyFile(file).then(
      (loaded) => replaceParts({ ...parts, [part]: loaded }),
      (failure: unknown) => setError(messageOf(failure)),
    );
  };

  const onExample = (example: string) => {
    loadExampleStudy({ baseUrl: examplesBaseUrl, example, fetchFn }).then(replaceParts, (failure: unknown) => setError(messageOf(failure)));
  };

  const call = (action: () => Promise<void>) => callApi(action, { setBusy, setError, setReport: session.setReport });

  const onValidate = () =>
    study &&
    call(async () => {
      session.setReport(await client.validate(study));
    });

  const onShowPlan = () =>
    study &&
    call(async () => {
      session.setView(await client.planView(study));
      dispatch({ type: "seek", step: 0 });
    });

  const sceneProps = view && { view, step, selectedCarrier, carriers, satellites, showOrbits };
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
      {view && sceneProps && (
        <div className="plan-view">
          <div className="globe">
            <div className="globe-toolbar">
              <label>
                View{" "}
                <select value={mode} onChange={(event) => setMode(event.target.value as SceneMode)}>
                  <option value="globe">3D globe</option>
                  <option value="flat">Flat map</option>
                </select>
              </label>
              <label>
                Satellites{" "}
                <select value={satelliteFilter} onChange={(event) => setSatelliteFilter(event.target.value as SatelliteFilter)}>
                  <option value="all">All satellites</option>
                  <option value="in_use">In use at this step</option>
                </select>
              </label>
              <label>
                <input type="checkbox" checked={showOrbits} onChange={(event) => setShowOrbits(event.target.checked)} /> Show orbits
              </label>
              <span className="legend-note muted">RF: spread beam to a footprint · Optical: single laser line · Backup: dashed</span>
            </div>
            {mode === "globe" ? (
              <Globe3D {...sceneProps} textureUrl={`${examplesBaseUrl}textures/earth-blue-marble.jpg`} />
            ) : (
              <FlatMapView {...sceneProps} />
            )}
            <StepControl
              state={playback}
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
            links={links}
            planes={planes}
          />
        </div>
      )}
    </div>
  );
}
