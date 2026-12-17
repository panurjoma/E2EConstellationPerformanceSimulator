import type { JsonObject, StudyRequest } from "../api/types";

export const STUDY_PARTS = ["scenario", "plan", "time_base"] as const;
export type StudyPart = (typeof STUDY_PARTS)[number];

export const PART_LABELS: Record<StudyPart, string> = { scenario: "Scenario", plan: "Plan", time_base: "Time base" };

export interface LoadedPart {
  name: string;
  value: JsonObject;
}

export type StudyParts = Partial<Record<StudyPart, LoadedPart>>;

/** JSON object of a study file; throws with the file name when the text is not a JSON object. */
export function parseStudyJson(text: string, { name }: { name: string }): JsonObject {
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch (error) {
    throw new Error(`${name} is not valid JSON: ${(error as SyntaxError).message}`);
  }
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error(`${name} must hold a JSON object`);
  }
  return value as JsonObject;
}

/** Text of a file read with ``FileReader``, which every browser (and jsdom) supports. */
export function fileText(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error ?? new Error("file could not be read"));
    reader.readAsText(file);
  });
}

export async function readStudyFile(file: File): Promise<LoadedPart> {
  return { name: file.name, value: parseStudyJson(await fileText(file), { name: file.name }) };
}

/** Request body when all three parts are loaded, otherwise ``null``. */
export function studyRequest(parts: StudyParts): StudyRequest | null {
  const { scenario, plan, time_base: timeBase } = parts;
  return scenario && plan && timeBase ? { scenario: scenario.value, plan: plan.value, time_base: timeBase.value } : null;
}

export interface ExampleStudy {
  id: string;
  label: string;
}

/** Bundled example studies, each a folder under ``public/examples/`` (ADR-E2EPS-037). */
export const EXAMPLE_STUDIES: readonly ExampleStudy[] = [
  { id: "constellation", label: "Constellation: 24 satellites, 4 carriers" },
  { id: "basic", label: "Basic: golden test study" },
  { id: "caribbean", label: "Caribbean cruise: 30 satellites, 5 carriers, Miami to a cruise ship" },
];

/** A bundled example study, read from ``baseUrl``/examples/``example``/. */
export async function loadExampleStudy({
  baseUrl,
  example = "basic",
  fetchFn = fetch,
}: {
  baseUrl: string;
  example?: string;
  fetchFn?: (input: string) => Promise<Response>;
}): Promise<Required<StudyParts>> {
  const entries = await Promise.all(
    STUDY_PARTS.map(async (part) => {
      const name = `${part}.json`;
      const response = await fetchFn(`${baseUrl}examples/${example}/${name}`);
      if (!response.ok) {
        throw new Error(`example ${name} not found (HTTP ${response.status})`);
      }
      return [part, { name: `example ${name}`, value: parseStudyJson(await response.text(), { name }) }] as const;
    }),
  );
  return Object.fromEntries(entries) as Required<StudyParts>;
}
