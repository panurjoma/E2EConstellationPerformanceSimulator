import type { StudyRequest } from "../api/types";
import type { StudyParts } from "../study/study";
import { STUDY_PARTS } from "../study/study";
import { cloneJson } from "./json";

/** Props of every builder section: the draft and the setter of its next version. */
export interface SectionProps {
  draft: StudyRequest;
  onChange: (next: StudyRequest) => void;
}

/** Session files of a draft, named ``<source> <part>.json``, each a deep copy so later edits do not leak into the session. */
export function draftParts(draft: StudyRequest, source: string): Required<StudyParts> {
  return Object.fromEntries(STUDY_PARTS.map((part) => [part, { name: `${source} ${part}.json`, value: cloneJson(draft[part]) }])) as Required<StudyParts>;
}

/** Whether the draft differs from its reference. */
export function isEdited(draft: StudyRequest | null, reference: StudyRequest | null): boolean {
  return JSON.stringify(draft) !== JSON.stringify(reference);
}
