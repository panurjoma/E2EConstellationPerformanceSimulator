import { useState } from "react";

import { EXAMPLE_STUDIES, PART_LABELS, STUDY_PARTS, type StudyPart, type StudyParts } from "../study/study";

export interface StudyLoaderProps {
  parts: StudyParts;
  onFile: (part: StudyPart, file: File) => void;
  onExample: (example: string) => void;
}

export function StudyLoader({ parts, onFile, onExample }: StudyLoaderProps) {
  const [example, setExample] = useState<string>(EXAMPLE_STUDIES[0]?.id ?? "basic");
  return (
    <section className="panel study-loader" aria-label="Study files">
      {STUDY_PARTS.map((part) => (
        <label key={part} className="file-picker">
          <span>{PART_LABELS[part]}</span>
          <input
            type="file"
            accept="application/json,.json"
            aria-label={`${PART_LABELS[part]} JSON`}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) {
                onFile(part, file);
              }
            }}
          />
          <span className="muted">{parts[part]?.name ?? "not loaded"}</span>
        </label>
      ))}
      <label>
        Example{" "}
        <select value={example} onChange={(event) => setExample(event.target.value)}>
          {EXAMPLE_STUDIES.map((study) => (
            <option key={study.id} value={study.id}>
              {study.label}
            </option>
          ))}
        </select>
      </label>
      <button type="button" onClick={() => onExample(example)}>
        Load example
      </button>
    </section>
  );
}
