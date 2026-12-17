import type { KpiRecord } from "../api/types";
import { KPI_GROUPS, kpiCards } from "../kpi/cards";

export function KpiCards({ record, title }: { record: KpiRecord; title: string }) {
  const cards = kpiCards(record);
  return (
    <section className="panel kpi-cards" aria-label="KPI cards">
      <h2>{title}</h2>
      {KPI_GROUPS.map((group) => (
        <div key={group} className="kpi-group">
          <h3>{group}</h3>
          <div className="kpi-grid">
            {cards
              .filter((card) => card.group === group)
              .map((card) => (
                <div key={card.label} className="kpi-card" aria-label={card.label}>
                  <span className="kpi-label">{card.label}</span>
                  <span className="kpi-value">{card.value}</span>
                  {card.detail && <span className="kpi-detail muted">{card.detail}</span>}
                </div>
              ))}
          </div>
        </div>
      ))}
    </section>
  );
}
