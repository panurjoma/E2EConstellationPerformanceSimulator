import { useState } from "react";

import type { ApiClient } from "../../api/client";
import type { StudyRequest } from "../../api/types";
import { draftParts, isEdited } from "../../builder/draft";
import { downloadText, studyFiles } from "../../builder/download";
import { cloneJson } from "../../builder/json";
import { useDraftValidation } from "../../builder/useDraftValidation";
import { EXAMPLE_STUDIES, loadExampleStudy, studyRequest } from "../../study/study";
import type { StudySession } from "../../study/useStudySession";
import { messageOf } from "../callApi";
import { ValidationPanel } from "../ValidationPanel";
import { AssistantPanel } from "./AssistantPanel";
import { AssetsSection } from "./AssetsSection";
import { CarriersSection } from "./CarriersSection";
import { ConstellationSection } from "./ConstellationSection";
import { EntriesSection } from "./EntriesSection";
import { RawJsonSection } from "./RawJsonSection";

const SECTIONS = [
  { id: "carriers", label: "Time base and carriers", Component: CarriersSection },
  { id: "entries", label: "Plan entries and routes", Component: EntriesSection },
  { id: "assets", label: "Assets", Component: AssetsSection },
  { id: "constellation", label: "Constellation", Component: ConstellationSection },
  { id: "raw", label: "Raw JSON", Component: RawJsonSection },
] as const;

type SectionId = (typeof SECTIONS)[number]["id"];

/** The loaded study of the shared session, as a reference. */
export const SESSION_REFERENCE = "session";

export interface BuilderTabProps {
  client: ApiClient;
  session: StudySession;
  examplesBaseUrl: string;
  fetchFn?: (input: string) => Promise<Response>;
}

interface Reference {
  label: string;
  study: StudyRequest;
  /** Bumped on every load so the sections restart from the new reference. */
  version: number;
}

/**
 * Prepares a new study from a reference one: edits a RAM deep copy, validates it after each edit, then applies it to
 * the shared session or downloads it (ADR-E2EPS-041).
 */
export function BuilderTab({ client, session, examplesBaseUrl, fetchFn }: BuilderTabProps) {
  const [source, setSource] = useState<string>(EXAMPLE_STUDIES[0]?.id ?? "basic");
  const [reference, setReference] = useState<Reference | null>(null);
  const [draft, setDraft] = useState<StudyRequest | null>(null);
  const [section, setSection] = useState<SectionId>("carriers");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const validation = useDraftValidation(client, draft);

  const start = (label: string, study: StudyRequest) => {
    setReference((previous) => ({ label, study, version: (previous?.version ?? 0) + 1 }));
    setDraft(cloneJson(study));
    setError(null);
    setNotice(null);
  };

  const onLoad = () => {
    if (source === SESSION_REFERENCE) {
      if (session.study !== null) {
        start("loaded study", cloneJson(session.study));
      }
      return;
    }
    loadExampleStudy({ baseUrl: examplesBaseUrl, example: source, fetchFn }).then(
      (parts) => {
        const study = studyRequest(parts);
        if (study !== null) {
          start(`example ${source}`, study);
        }
      },
      (failure: unknown) => setError(messageOf(failure)),
    );
  };

  const onEdit = (next: StudyRequest) => {
    setDraft(next);
    setNotice(null);
  };

  const onAssistantLoad = (study: StudyRequest) => {
    if (reference === null) {
      start("assistant proposal", study);
      return;
    }
    // Keep the reference so the proposal shows as edited and can be reset; the version bump remounts the sections.
    setReference({ ...reference, version: reference.version + 1 });
    setDraft(cloneJson(study));
    setError(null);
    setNotice("Assistant proposal loaded into the builder draft.");
  };

  const onApply = () => {
    if (draft !== null) {
      session.replace(draftParts(draft, "builder"));
      setNotice("Applied to the shared study: the other tabs now show the builder draft.");
    }
  };

  const active = SECTIONS.find((item) => item.id === section) ?? SECTIONS[0];
  const edited = isEdited(draft, reference?.study ?? null);

  return (
    <div className="builder">
      <section className="panel study-loader" aria-label="Reference study">
        <label>
          Reference{" "}
          <select value={source} onChange={(event) => setSource(event.target.value)}>
            {EXAMPLE_STUDIES.map((study) => (
              <option key={study.id} value={study.id}>
                {study.label}
              </option>
            ))}
            <option value={SESSION_REFERENCE} disabled={session.study === null}>
              Study loaded in Scenario and plan
            </option>
          </select>
        </label>
        <button type="button" onClick={onLoad}>
          Load reference
        </button>
        <button type="button" disabled={!edited || reference === null} onClick={() => reference && start(reference.label, reference.study)}>
          Reset to reference
        </button>
        <button type="button" disabled={draft === null} onClick={onApply}>
          Apply to study
        </button>
        <button type="button" disabled={draft === null} onClick={() => draft && studyFiles(draft).forEach(({ name, text }) => downloadText(name, text))}>
          Download JSON
        </button>
        <span className="muted">{reference === null ? "no reference loaded" : `${reference.label}${edited ? " · edited" : ""}`}</span>
      </section>
      {error !== null && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {notice !== null && <p className="valid">{notice}</p>}
      <AssistantPanel client={client} draft={draft} onLoad={onAssistantLoad} />
      {draft !== null && reference !== null && (
        <div className="builder-layout">
          <section className="panel" aria-label="Study draft">
            <div className="panel-tabs" role="tablist" aria-label="Builder sections">
              {SECTIONS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={section === item.id}
                  className={section === item.id ? "active" : undefined}
                  onClick={() => setSection(item.id)}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <active.Component key={`${active.id}:${reference.version}`} draft={draft} onChange={onEdit} />
          </section>
          <aside aria-label="Draft validation">
            <p className="muted">{validation.pending ? "Validating…" : "Validated after each edit"}</p>
            {validation.error !== null && (
              <p className="error" role="alert">
                {validation.error}
              </p>
            )}
            {validation.report !== null && <ValidationPanel report={validation.report} />}
          </aside>
        </div>
      )}
    </div>
  );
}
