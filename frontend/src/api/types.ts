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

export interface AssistantRequest {
  message: string;
  draft: StudyRequest | null;
}

/** Assistant turn (ADR-E2EPS-042): ``proposal`` is the proposed study, with its validation or the errors that stop it parsing. */
export interface AssistantReply {
  reply: string;
  proposal: JsonObject | null;
  validation: ValidationReport | null;
  errors: string[];
}

/** Live step of an assistant turn: the agent's intent, an intermediate message, a tool call or a streamed text chunk. */
export interface AssistantProgress {
  kind: "intent" | "message" | "tool" | "delta";
  text: string;
}

/** One NDJSON line of ``POST /assistant/stream``. */
export type AssistantStreamEvent =
  | ({ type: "progress" } & AssistantProgress)
  | { type: "reply"; reply: AssistantReply }
  | { type: "error"; detail: string };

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
  nodes: string[];
  hops?: HopView[];
}

export interface TerminalPath {
  terminal_id: string;
  path: PathView;
}

export interface EntryView {
  entry_index: number;
  carrier_id: string;
  steps: number[];
  terminals: TerminalPath[];
}

export interface PlanView {
  offsets_s: number[];
  nodes: NodeTrack[];
  entries: EntryView[];
}

/** A float of the KPI report; ``null`` where the backend value is NaN or infinite (strict JSON). */
export type Metric = number | null;

/** Percentile values keyed ``p<q>``, for example ``p95``. */
export type Percentiles = Record<string, Metric>;

export interface KpiRecord {
  available_fraction: Metric;
  demand_met_fraction: Metric;
  throughput_mean_bps: Metric;
  throughput_percentiles_bps: Percentiles;
  goodput_mean_bps: Metric;
  delay_mean_s: Metric;
  delay_percentiles_s: Percentiles;
  jitter_s: Metric;
  delay_change_mean_s: Metric;
  capacity_mean_bps: Metric;
  spectral_efficiency_bps_per_hz: Metric;
  sinr_percentiles_db: Percentiles;
  margin_percentiles_db: Percentiles;
  modcod_fraction: Metric[] | null;
  outage_count: number;
  outage_mean_s: Metric;
  outage_max_s: Metric;
  mtbo_s: Metric;
  delivered_bits: Metric;
  unmet_bits: Metric;
  demand_satisfaction: Metric;
  loss_rate: Metric;
  utilisation_mean: Metric;
  utilisation_peak: Metric;
  fairness_jain: Metric;
}

export interface CarrierKpiRecord extends KpiRecord {
  carrier_id: string;
}

export interface TerminalKpiRecord extends KpiRecord {
  carrier_id: string;
  terminal_id: string;
}

export type AssetResource = "power" | "bandwidth" | "throughput";

export interface AssetUsageRecord {
  node_kind: string;
  node_id: string | null;
  port: string | null;
  direction: string;
  resource: AssetResource;
  capacity: Metric;
  used_mean: Metric;
  used_peak: Metric;
  used_p95: Metric;
  utilisation_mean: Metric;
  utilisation_peak: Metric;
  utilisation_p95: Metric;
  over_capacity_fraction: Metric;
}

export interface AssetReport {
  interfaces: AssetUsageRecord[];
  nodes: AssetUsageRecord[];
  fleet: AssetUsageRecord[];
}

export interface KpiReport {
  percentiles: number[];
  run: KpiRecord;
  carriers: CarrierKpiRecord[];
  terminals: TerminalKpiRecord[];
  assets: AssetReport | null;
  validation: ValidationReport | null;
}

export interface TerminalStepSeries {
  terminal_id: string;
  scheduled: boolean[];
  available: boolean[];
  reason: string[];
  modcod_index: number[];
  demand_bps: Metric[];
  throughput_bps: Metric[];
  goodput_bps: Metric[];
  sinr_db: Metric[];
  margin_db: Metric[];
  delay_s: Metric[];
}

export interface CarrierStepSeries {
  carrier_id: string;
  entry_index: number[];
  throughput_bps: Metric[];
  goodput_bps: Metric[];
  terminals: TerminalStepSeries[];
}

export interface AssetStepSeries {
  node_kind: string;
  node_id: string;
  port: string;
  direction: string;
  resource: AssetResource;
  capacity: Metric;
  used: Metric[];
}

export interface RunSeries {
  offsets_s: number[];
  carriers: CarrierStepSeries[];
  assets: AssetStepSeries[];
}

/** ``POST /run``: the KPI report and the per-step series of the run. */
export interface RunResult {
  kpis: KpiReport;
  series: RunSeries;
}
