import { useState } from "react";

import type { JsonObject } from "../../api/types";
import { type FieldSpec, fromDisplay, toDisplay } from "../../builder/fields";

export interface FieldInputProps {
  spec: FieldSpec;
  value: unknown;
  onChange: (value: unknown) => void;
  options?: readonly string[];
  label?: string;
}

/** Input of one field; a number keeps the typed text until it parses, so partial input like ``1.`` is not reset. */
export function FieldInput({ spec, value, onChange, options, label = spec.label }: FieldInputProps) {
  const shown = toDisplay(value, spec.scale);
  const [text, setText] = useState(shown);
  const [synced, setSynced] = useState(shown);
  if (shown !== synced) {
    setSynced(shown);
    setText(shown);
  }
  if (spec.type === "select") {
    const choices = options ?? spec.options ?? [];
    const all = typeof value === "string" && !choices.includes(value) ? [value, ...choices] : choices;
    return (
      <select aria-label={label} value={typeof value === "string" ? value : ""} onChange={(event) => onChange(event.target.value)}>
        {all.map((choice) => (
          <option key={choice} value={choice}>
            {choice}
          </option>
        ))}
      </select>
    );
  }
  return (
    <input
      aria-label={label}
      type="text"
      inputMode={spec.type === "number" ? "decimal" : undefined}
      value={text}
      placeholder={spec.optional ? "default" : undefined}
      onChange={(event) => {
        const next = event.target.value;
        setText(next);
        const stored = fromDisplay(spec, next);
        if (stored !== null) {
          setSynced(toDisplay(stored, spec.scale));
          onChange(stored);
        }
      }}
    />
  );
}

export interface FieldGridProps {
  label: string;
  fields: readonly FieldSpec[];
  value: JsonObject;
  onChange: (key: string, value: unknown) => void;
  options?: Record<string, readonly string[]>;
}

/** Labelled inputs of ``fields`` for one JSON object. */
export function FieldGrid({ label, fields, value, onChange, options = {} }: FieldGridProps) {
  return (
    <fieldset className="field-grid" aria-label={label}>
      <legend>{label}</legend>
      {fields.map((spec) => (
        <label key={spec.key}>
          <span>{spec.label}</span>
          <FieldInput spec={spec} value={value[spec.key]} options={options[spec.key]} label={`${label} ${spec.label}`} onChange={(next) => onChange(spec.key, next)} />
        </label>
      ))}
    </fieldset>
  );
}

/** Text input that commits on blur or Enter, for ids whose change renames references. */
export function CommitInput({ label, value, onCommit }: { label: string; value: string; onCommit: (value: string) => void }) {
  const [text, setText] = useState(value);
  const [synced, setSynced] = useState(value);
  if (value !== synced) {
    setSynced(value);
    setText(value);
  }
  const commit = () => {
    const next = text.trim();
    if (next !== value) {
      onCommit(next);
    }
    setText(value);
  };
  return (
    <input
      aria-label={label}
      type="text"
      value={text}
      onChange={(event) => setText(event.target.value)}
      onBlur={commit}
      onKeyDown={(event) => {
        if (event.key === "Enter") {
          commit();
        }
      }}
    />
  );
}
