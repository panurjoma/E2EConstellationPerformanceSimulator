import type { StudyRequest } from "../api/types";
import { STUDY_PARTS } from "../study/study";

/** File name and pretty JSON text of each study part. */
export function studyFiles(study: StudyRequest): { name: string; text: string }[] {
  return STUDY_PARTS.map((part) => ({ name: `${part}.json`, text: `${JSON.stringify(study[part], null, 2)}\n` }));
}

/** Saves ``text`` as ``name`` through a temporary object URL. */
export function downloadText(name: string, text: string, { doc = document }: { doc?: Document } = {}): void {
  const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  const anchor = doc.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}
