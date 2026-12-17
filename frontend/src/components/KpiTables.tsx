import type { KpiRecord, KpiReport } from "../api/types";
import { formatBps, formatDb, formatMs, formatPercent } from "../kpi/format";
import { type Scope, scopeKey } from "../kpi/scope";

export interface KpiTablesProps {
  report: KpiReport;
  selected: Scope[];
  onSelect: (scope: Scope) => void;
}

const COLUMNS: { label: string; value: (record: KpiRecord) => string }[] = [
  { label: "Availability", value: (record) => formatPercent(record.available_fraction) },
  { label: "Demand met", value: (record) => formatPercent(record.demand_met_fraction) },
  { label: "Throughput", value: (record) => formatBps(record.throughput_mean_bps) },
  { label: "SINR p50", value: (record) => formatDb(record.sinr_percentiles_db.p50 ?? null) },
  { label: "Delay", value: (record) => formatMs(record.delay_mean_s) },
  { label: "Outages", value: (record) => String(record.outage_count) },
];

function Row({ id, record, scope, selected, onSelect }: { id: string[]; record: KpiRecord; scope: Scope; selected: Scope[]; onSelect: (scope: Scope) => void }) {
  const active = selected.some((item) => scopeKey(item) === scopeKey(scope));
  return (
    <tr className={active ? "active" : undefined} onClick={() => onSelect(scope)} aria-selected={active}>
      {id.map((cell, index) => (
        <td key={index}>{cell}</td>
      ))}
      {COLUMNS.map((column) => (
        <td key={column.label}>{column.value(record)}</td>
      ))}
    </tr>
  );
}

/** Carrier and terminal KPI tables; a click on a row adds that scope to the selection or removes it. */
export function KpiTables({ report, selected, onSelect }: KpiTablesProps) {
  const header = (ids: string[]) => (
    <thead>
      <tr>
        {[...ids, ...COLUMNS.map((column) => column.label)].map((label) => (
          <th key={label}>{label}</th>
        ))}
      </tr>
    </thead>
  );
  return (
    <section className="panel kpi-tables" aria-label="KPI tables">
      <table aria-label="Carrier KPIs">
        {header(["Carrier"])}
        <tbody>
          {report.carriers.map((record) => (
            <Row key={record.carrier_id} id={[record.carrier_id]} record={record} scope={{ kind: "carrier", carrierId: record.carrier_id }} selected={selected} onSelect={onSelect} />
          ))}
        </tbody>
      </table>
      <table aria-label="Terminal KPIs">
        {header(["Terminal", "Carrier"])}
        <tbody>
          {report.terminals.map((record) => (
            <Row
              key={`${record.carrier_id}/${record.terminal_id}`}
              id={[record.terminal_id, record.carrier_id]}
              record={record}
              scope={{ kind: "terminal", carrierId: record.carrier_id, terminalId: record.terminal_id }}
              selected={selected}
              onSelect={onSelect}
            />
          ))}
        </tbody>
      </table>
    </section>
  );
}
