import type { KpiRecord, Percentiles } from "../api/types";
import { formatBits, formatBps, formatDb, formatMs, formatNumber, formatPercent, formatSeconds } from "./format";

export interface KpiCard {
  label: string;
  value: string;
  detail: string;
  group: KpiGroup;
}

export type KpiGroup = "Service" | "Throughput" | "Link" | "Latency" | "Outages" | "Resources";

export const KPI_GROUPS: readonly KpiGroup[] = ["Service", "Throughput", "Link", "Latency", "Outages", "Resources"];

/** ``p5 / p50 / p95`` style summary of the percentiles, in the key order of the report. */
export function percentileSummary(percentiles: Percentiles, render: (value: number | null) => string): string {
  const keys = Object.keys(percentiles);
  return keys.length === 0 ? "" : `${keys.join(" / ")}: ${keys.map((key) => render(percentiles[key] ?? null)).join(" / ")}`;
}

export interface ComparisonRow {
  group: KpiGroup;
  label: string;
  values: string[];
}

/** The headline KPIs of several records side by side: one row per KPI, one value per record. */
export function comparisonRows(records: KpiRecord[]): ComparisonRow[] {
  const cards = records.map(kpiCards);
  return (cards[0] ?? []).map((card, index) => ({
    group: card.group,
    label: card.label,
    values: cards.map((items) => items[index]?.value ?? ""),
  }));
}

/** Headline KPI cards of one record (run, carrier or terminal), grouped for the dashboard. */
export function kpiCards(record: KpiRecord): KpiCard[] {
  const card = (group: KpiGroup, label: string, value: string, detail = ""): KpiCard => ({ group, label, value, detail });
  return [
    card("Service", "Availability", formatPercent(record.available_fraction), "scheduled steps with service"),
    card("Service", "Demand met", formatPercent(record.demand_met_fraction), "scheduled steps meeting the demand"),
    card("Service", "Demand satisfaction", formatPercent(record.demand_satisfaction), "delivered over demanded bits"),
    card("Service", "Fairness (Jain)", formatNumber(record.fairness_jain), "1 is a perfectly fair share"),
    card("Throughput", "Throughput (mean)", formatBps(record.throughput_mean_bps), percentileSummary(record.throughput_percentiles_bps, formatBps)),
    card("Throughput", "Goodput (mean)", formatBps(record.goodput_mean_bps), `loss rate ${formatPercent(record.loss_rate, 2)}`),
    card("Throughput", "Path capacity (mean)", formatBps(record.capacity_mean_bps), "per served terminal"),
    card("Throughput", "Delivered", formatBits(record.delivered_bits), `unmet ${formatBits(record.unmet_bits)}`),
    card("Link", "Spectral efficiency", `${formatNumber(record.spectral_efficiency_bps_per_hz)} bit/s/Hz`),
    card("Link", "SINR", formatDb(record.sinr_percentiles_db.p50 ?? null), percentileSummary(record.sinr_percentiles_db, formatDb)),
    card("Link", "Link margin", formatDb(record.margin_percentiles_db.p50 ?? null), percentileSummary(record.margin_percentiles_db, formatDb)),
    card("Latency", "Delay (mean)", formatMs(record.delay_mean_s), percentileSummary(record.delay_percentiles_s, formatMs)),
    card("Latency", "Jitter (p99 − p50)", formatMs(record.jitter_s, 2), `mean step change ${formatMs(record.delay_change_mean_s, 2)}`),
    card("Outages", "Outages", String(record.outage_count), `mean ${formatSeconds(record.outage_mean_s)} · max ${formatSeconds(record.outage_max_s)}`),
    card("Outages", "MTBO", formatSeconds(record.mtbo_s), "mean time between outages"),
    card(
      "Resources",
      "Airtime utilisation (mean)",
      formatPercent(record.utilisation_mean),
      record.utilisation_mean === null ? "per carrier: select a carrier" : `peak ${formatPercent(record.utilisation_peak)}`,
    ),
  ];
}
