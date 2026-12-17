import { type MultiSelectOption, selectionSummary, toggleValue } from "./multiSelectOptions";

export interface MultiSelectProps {
  label: string;
  options: MultiSelectOption[];
  selected: string[];
  onChange: (selected: string[]) => void;
}

/** Collapsible checkbox list for choosing several options. */
export function MultiSelect({ label, options, selected, onChange }: MultiSelectProps) {
  return (
    <details className="multi-select">
      <summary>
        {label}: {selectionSummary(options, selected)}
      </summary>
      <div role="group" aria-label={label}>
        {options.map((option) => (
          <label key={option.value}>
            <input type="checkbox" checked={selected.includes(option.value)} onChange={() => onChange(toggleValue(options, selected, option.value))} />{" "}
            {option.label}
          </label>
        ))}
      </div>
    </details>
  );
}
