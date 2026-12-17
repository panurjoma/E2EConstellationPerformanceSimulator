import type { CarrierStepSeries, KpiRecord, KpiReport, Metric, RunSeries, TerminalStepSeries } from "../api/types";

/** What the dashboard summarises: the whole run, one carrier or one terminal of a carrier. */
export type Scope = { kind: "run" } | { kind: "carrier"; carrierId: string } | { kind: "terminal"; carrierId: string; terminalId: string };

export const RUN_SCOPE: Scope = { kind: "run" };

export interface ScopeOption {
  key: string;
  label: string;
  scope: Scope;
}

export function scopeKey(scope: Scope): string {
  if (scope.kind === "run") return "run";
  return scope.kind === "carrier" ? `carrier:${scope.carrierId}` : `terminal:${scope.carrierId}:${scope.terminalId}`;
}

export function scopeLabel(scope: Scope): string {
  if (scope.kind === "run") return "Whole run";
  return scope.kind === "carrier" ? `Carrier ${scope.carrierId}` : `Terminal ${scope.terminalId} on ${scope.carrierId}`;
}

/** Run, then each carrier followed by its terminals, in report order. */
export function scopeOptions(report: KpiReport): ScopeOption[] {
  const scopes: Scope[] = [RUN_SCOPE];
  for (const carrier of report.carriers) {
    scopes.push({ kind: "carrier", carrierId: carrier.carrier_id });
    for (const terminal of report.terminals.filter((item) => item.carrier_id === carrier.carrier_id)) {
      scopes.push({ kind: "terminal", carrierId: carrier.carrier_id, terminalId: terminal.terminal_id });
    }
  }
  return scopes.map((scope) => ({ key: scopeKey(scope), label: scopeLabel(scope), scope }));
}

/** KPI record of the scope; null when the scope is not in the report. */
export function scopeRecord(report: KpiReport, scope: Scope): KpiRecord | null {
  if (scope.kind === "run") return report.run;
  if (scope.kind === "carrier") return report.carriers.find((item) => item.carrier_id === scope.carrierId) ?? null;
  return report.terminals.find((item) => item.carrier_id === scope.carrierId && item.terminal_id === scope.terminalId) ?? null;
}

export interface ScopedTerminal {
  carrierId: string;
  series: TerminalStepSeries;
}

/** Terminal series covered by the scope, labelled with their carrier. */
export function scopeTerminals(series: RunSeries, scope: Scope): ScopedTerminal[] {
  const carriers: CarrierStepSeries[] = scope.kind === "run" ? series.carriers : series.carriers.filter((item) => item.carrier_id === scope.carrierId);
  return carriers.flatMap((carrier) =>
    carrier.terminals
      .filter((terminal) => scope.kind !== "terminal" || terminal.terminal_id === scope.terminalId)
      .map((terminal) => ({ carrierId: carrier.carrier_id, series: terminal })),
  );
}

/** Element-wise sum, null at steps where every input is null. */
export function sumSeries(series: Metric[][], length: number): Metric[] {
  return Array.from({ length }, (_, step) => {
    const values = series.map((item) => item[step] ?? null).filter((value): value is number => value !== null);
    return values.length === 0 ? null : values.reduce((total, value) => total + value, 0);
  });
}

export interface RateSeries {
  throughput: Metric[];
  goodput: Metric[];
  demand: Metric[];
}

/** Aggregated throughput, goodput and scheduled demand of the scope per step. */
export function scopeRates(series: RunSeries, scope: Scope): RateSeries {
  const length = series.offsets_s.length;
  const terminals = scopeTerminals(series, scope).map((item) => item.series);
  const demand = sumSeries(
    terminals.map((terminal) => terminal.demand_bps.map((value, step) => (terminal.scheduled[step] ? value : null))),
    length,
  );
  if (scope.kind === "terminal") {
    const [terminal] = terminals;
    return { throughput: terminal?.throughput_bps ?? [], goodput: terminal?.goodput_bps ?? [], demand };
  }
  const carriers = scope.kind === "run" ? series.carriers : series.carriers.filter((item) => item.carrier_id === scope.carrierId);
  return {
    throughput: sumSeries(carriers.map((carrier) => carrier.throughput_bps), length),
    goodput: sumSeries(carriers.map((carrier) => carrier.goodput_bps), length),
    demand,
  };
}

/** Scopes of ``selection`` still among ``options``, the whole run when none is. */
export function keptScopes(selection: Scope[], options: ScopeOption[]): Scope[] {
  const keys = new Set(options.map((option) => option.key));
  const kept = selection.filter((scope) => keys.has(scopeKey(scope)));
  return kept.length > 0 ? kept : [RUN_SCOPE];
}

/**
 * Adds ``scope`` to the selection or removes it. Picking a scope while only the default whole run is selected replaces
 * it; removing the last scope falls back to the whole run.
 */
export function toggleScope(selection: Scope[], scope: Scope): Scope[] {
  const key = scopeKey(scope);
  if (selection.length === 1 && scopeKey(selection[0] as Scope) === "run" && key !== "run") {
    return [scope];
  }
  const next = selection.some((item) => scopeKey(item) === key) ? selection.filter((item) => scopeKey(item) !== key) : [...selection, scope];
  return next.length > 0 ? next : [RUN_SCOPE];
}

/** Terminal series covered by any of the scopes, each once, in selection order. */
export function selectionTerminals(series: RunSeries, scopes: Scope[]): ScopedTerminal[] {
  const seen = new Set<string>();
  return scopes
    .flatMap((scope) => scopeTerminals(series, scope))
    .filter((terminal) => {
      const key = `${terminal.carrierId}/${terminal.series.terminal_id}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
}

/** Carrier whose MODCOD table applies to the scope, null for the whole run (several tables may apply). */
export function scopeCarrier(scope: Scope): string | null {
  return scope.kind === "run" ? null : scope.carrierId;
}
