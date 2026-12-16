import type { JsonObject } from "../api/types";

export interface CarrierConfig {
  id: string;
  centerFrequencyHz: number | null;
  bandwidthHz: number | null;
  rolloff: number | null;
  modcodTableId: string | null;
  implementationLossDb: number | null;
}

export interface TerminalAssignmentSummary {
  terminalId: string;
  share: number | null;
  demandBps: number | null;
}

export interface EntrySummary {
  entryIndex: number;
  carrierId: string;
  startUtc: string;
  endUtc: string;
  interferenceMode: string;
  beamIds: string[];
  terminals: TerminalAssignmentSummary[];
}

export function objects(value: unknown): JsonObject[] {
  return Array.isArray(value) ? value.filter((item): item is JsonObject => typeof item === "object" && item !== null) : [];
}

export function numberOrNull(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export function stringOr(value: unknown, fallback: string): string {
  return typeof value === "string" ? value : fallback;
}

/** Configuration of every carrier in the scenario catalogue. */
export function scenarioCarriers(scenario: JsonObject): CarrierConfig[] {
  return objects(scenario.carriers).map((carrier) => ({
    id: stringOr(carrier.id, "?"),
    centerFrequencyHz: numberOrNull(carrier.center_frequency_hz),
    bandwidthHz: numberOrNull(carrier.bandwidth_hz),
    rolloff: numberOrNull(carrier.rolloff),
    modcodTableId: typeof carrier.modcod_table_id === "string" ? carrier.modcod_table_id : null,
    implementationLossDb: numberOrNull(carrier.implementation_loss_db ?? 0),
  }));
}

/** Plan entries in plan order; ``entryIndex`` is the index the API uses. */
export function planEntries(plan: JsonObject): EntrySummary[] {
  return objects(plan.entries).map((entry, entryIndex) => ({
    entryIndex,
    carrierId: stringOr(entry.carrier_id, "?"),
    startUtc: stringOr(entry.start_utc, ""),
    endUtc: stringOr(entry.end_utc, ""),
    interferenceMode: stringOr(entry.interference_mode, "delta_only"),
    beamIds: objects(entry.beams).map((beam) => stringOr(beam.beam_id, "?")),
    terminals: objects(entry.terminals).map((terminal) => ({
      terminalId: stringOr(terminal.terminal_id, "?"),
      share: numberOrNull(terminal.share),
      demandBps: numberOrNull(terminal.demand_bps),
    })),
  }));
}

/** Carrier ids of the scenario and the plan, scenario order first, without duplicates. */
export function carrierIds({ scenario, plan }: { scenario: JsonObject; plan: JsonObject }): string[] {
  const ids = [...scenarioCarriers(scenario).map((carrier) => carrier.id), ...planEntries(plan).map((entry) => entry.carrierId)];
  return [...new Set(ids)];
}
