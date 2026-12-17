export interface MultiSelectOption {
  value: string;
  label: string;
}

/** Summary of the selection: the single label, or how many of the options are selected. */
export function selectionSummary(options: MultiSelectOption[], selected: string[]): string {
  const chosen = options.filter((option) => selected.includes(option.value));
  if (chosen.length === 0) return "none";
  if (chosen.length === 1) return chosen[0]?.label ?? "";
  return `${chosen.length} of ${options.length} selected`;
}

/** Adds ``value`` to the selection, or removes it, keeping the options' order. */
export function toggleValue(options: MultiSelectOption[], selected: string[], value: string): string[] {
  const next = selected.includes(value) ? selected.filter((item) => item !== value) : [...selected, value];
  return options.map((option) => option.value).filter((item) => next.includes(item));
}
