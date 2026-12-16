import { PART_LABELS, STUDY_PARTS, type StudyPart, type StudyParts } from "../study/study";

export interface StudyLoaderProps {
  parts: StudyParts;
  onFile: (part: StudyPart, file: File) => void;
  onExample: () => void;
}

export function StudyLoader({ parts, onFile, onExample }: StudyLoaderProps) {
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
      <button type="button" onClick={onExample}>
        Load example
      </button>
    </section>
  );
}
