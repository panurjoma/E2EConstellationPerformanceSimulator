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

/** One closed orbit period of a satellite, frozen at the epoch Earth rotation (ADR-E2EPS-037). */
export interface OrbitRing {
  lat_deg: number[];
  lon_deg: number[];
  alt_m: number[];
}

export interface NodeTrack {
  node_id: string;
  kind: "satellite" | "gateway" | "user_terminal";
  subtype: string;
  lat_deg: (number | null)[];
  lon_deg: (number | null)[];
  alt_m: (number | null)[];
  orbit?: OrbitRing | null;
}

export type LinkTechnology = "rf" | "optical";

export interface InterfaceView {
  port: string;
  technology: LinkTechnology;
  antenna_type?: string | null;
  band?: string | null;
  wavelength_nm?: number | null;
  data_rate_bps?: number | null;
}

/** One hop of a path; ``error`` replaces the link fields when the hop cannot be resolved against the scenario. */
export interface HopView {
  tx: string;
  rx: string;
  link_class?: string | null;
  technology?: LinkTechnology | null;
  tx_interface?: InterfaceView | null;
  rx_interface?: InterfaceView | null;
  error?: string | null;
}

export interface PathView {
  beam_id: string;
  rank: number;
  nodes: string[];
  hops?: HopView[];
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
