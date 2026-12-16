// Types of the E2EPS API bodies (src/e2eps/api, ADR-E2EPS-035). NaN and infinite values arrive as null.

export type JsonObject = Record<string, unknown>;

export interface StudyRequest {
  scenario: JsonObject;
  plan: JsonObject;
  time_base: JsonObject;
}

export interface Health {
  status: string;
  version: string;
}

export type Tier = 0 | 1 | 2;

export interface Violation {
  tier: Tier;
  rule: string;
  element: string;
  message: string;
  entry_index: number | null;
  first_step: number | null;
  step_count: number | null;
  measured: number | null;
  limit: number | null;
}

export interface ValidationReport {
  valid: boolean;
  violations: Violation[];
  counts: Record<string, number>;
}

export interface RejectedPlan {
  detail: string;
  validation: ValidationReport;
}

export interface NodeTrack {
  node_id: string;
  kind: "satellite" | "gateway" | "user_terminal";
  subtype: string;
  lat_deg: (number | null)[];
  lon_deg: (number | null)[];
  alt_m: (number | null)[];
}

export interface PathView {
  beam_id: string;
  rank: number;
  nodes: string[];
}

export interface TerminalPaths {
  terminal_id: string;
  paths: PathView[];
}

export interface EntryView {
  entry_index: number;
  carrier_id: string;
  steps: number[];
  terminals: TerminalPaths[];
}

export interface PlanView {
  offsets_s: number[];
  nodes: NodeTrack[];
  entries: EntryView[];
}
