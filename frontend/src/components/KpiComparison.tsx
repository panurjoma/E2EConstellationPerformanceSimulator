import type { KpiRecord } from "../api/types";
import { comparisonRows } from "../kpi/cards";

export interface KpiComparisonProps {
  titles: string[];
  records: KpiRecord[];
}

/** Headline KPIs of the selected scopes side by side. */
export function KpiComparison({ titles, records }: KpiComparisonProps) {
  const rows = comparisonRows(records);
  return (
    <section className="panel kpi-comparison" aria-label="KPI comparison">
      <table aria-label="KPI comparison table">
        <thead>
          <tr>
            <th>KPI</th>
            {titles.map((title) => (
              <th key={title}>{title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.label}>
              <th scope="row" title={row.group}>
                {row.label}
              </th>
              {row.values.map((value, index) => (
                <td key={titles[index] ?? index}>{value}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
