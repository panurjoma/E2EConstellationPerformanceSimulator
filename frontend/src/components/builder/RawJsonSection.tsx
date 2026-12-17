import { useState } from "react";

import type { SectionProps } from "../../builder/draft";
import { PART_LABELS, parseStudyJson, STUDY_PARTS, type StudyPart } from "../../study/study";
import { messageOf } from "../callApi";

/** One study file as editable JSON, for fields the forms do not cover (MODCOD tables, impairments, deltas, motion). */
function PartEditor({ part, draft, onChange }: SectionProps & { part: StudyPart }) {
  const [text, setText] = useState(() => JSON.stringify(draft[part], null, 2));
  const [error, setError] = useState<string | null>(null);
  const apply = () => {
    try {
      onChange({ ...draft, [part]: parseStudyJson(text, { name: `${part}.json` }) });
      setError(null);
    } catch (failure) {
      setError(messageOf(failure));
    }
  };
  return (
    <>
      <textarea aria-label={`${PART_LABELS[part]} JSON text`} spellCheck={false} value={text} onChange={(event) => setText(event.target.value)} rows={24} />
      <div className="builder-card-head">
        <button type="button" onClick={apply}>
          Apply JSON
        </button>
        {error !== null && (
          <span className="error" role="alert">
            {error}
          </span>
        )}
      </div>
    </>
  );
}

export function RawJsonSection({ draft, onChange }: SectionProps) {
  const [part, setPart] = useState<StudyPart>("scenario");
  return (
    <div className="builder-section raw-json">
      <label>
        File{" "}
        <select value={part} onChange={(event) => setPart(event.target.value as StudyPart)}>
          {STUDY_PARTS.map((item) => (
            <option key={item} value={item}>
              {PART_LABELS[item]}
            </option>
          ))}
        </select>
      </label>
      {/* Remounting on a draft change discards unapplied text, so the editor always starts from the current draft. */}
      <PartEditor key={`${part}:${JSON.stringify(draft[part])}`} part={part} draft={draft} onChange={onChange} />
    </div>
  );
}
