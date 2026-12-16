import { useState } from "react";

import { scaled } from "../planView/format";
import type { LinkRow } from "../planView/links";
import type { CarrierConfig, EntrySummary } from "../study/carriers";
import type { OrbitalPlane } from "../study/constellation";
import { ConstellationTable } from "./ConstellationTable";
import { LinksTable } from "./LinksTable";

export interface CarrierPanelProps {
  carriers: string[];
  selected: string | null;
  onSelect: (carrierId: string | null) => void;
  config: CarrierConfig | null;
  entries: EntrySummary[];
  activeEntryIndices: Set<number>;
  /** Hops of the selected carrier (all carriers when none is selected). */
  links: LinkRow[];
  planes: OrbitalPlane[];
}

const PANEL_TABS = ["Carrier", "Links", "Constellation"] as const;
type PanelTab = (typeof PANEL_TABS)[number];

const ALL = "__all__";

export function CarrierPanel({ carriers, selected, onSelect, config, entries, activeEntryIndices, links, planes }: CarrierPanelProps) {
  const [tab, setTab] = useState<PanelTab>("Carrier");
  return (
    <section className="panel carrier-panel" aria-label="Carrier details">
      <div className="panel-tabs" role="tablist" aria-label="Details">
        {PANEL_TABS.map((name) => (
          <button key={name} type="button" role="tab" aria-selected={tab === name} className={tab === name ? "active" : undefined} onClick={() => setTab(name)}>
            {name}
          </button>
        ))}
      </div>
      <label>
        Carrier{" "}
        <select value={selected ?? ALL} onChange={(event) => onSelect(event.target.value === ALL ? null : event.target.value)}>
          <option value={ALL}>All carriers</option>
          {carriers.map((carrier) => (
            <option key={carrier} value={carrier}>
              {carrier}
            </option>
          ))}
        </select>
      </label>
      {tab === "Links" && <LinksTable rows={links} activeEntryIndices={activeEntryIndices} />}
      {tab === "Constellation" && <ConstellationTable planes={planes} />}
      {tab === "Carrier" && selected !== null && config === null && <p className="muted">Carrier {selected} is not in the scenario catalogue.</p>}
      {tab === "Carrier" && config && (
        <dl className="carrier-config">
          <dt>Centre frequency</dt>
          <dd>{scaled(config.centerFrequencyHz, { factor: 1e9, unit: "GHz", digits: 3 })}</dd>
          <dt>Bandwidth</dt>
          <dd>{scaled(config.bandwidthHz, { factor: 1e6, unit: "MHz" })}</dd>
          <dt>Roll-off</dt>
          <dd>{config.rolloff ?? "—"}</dd>
          <dt>MODCOD table</dt>
          <dd>{config.modcodTableId ?? "—"}</dd>
          <dt>Implementation loss</dt>
          <dd>{scaled(config.implementationLossDb, { factor: 1, unit: "dB" })}</dd>
        </dl>
      )}
      {tab === "Carrier" && selected !== null && (
        <table className="entries">
          <caption>Plan entries of {selected}</caption>
          <thead>
            <tr>
              <th>Entry</th>
              <th>Window (UTC)</th>
              <th>Beams</th>
              <th>Terminals (share, demand)</th>
              <th>Interference</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => (
              <tr key={entry.entryIndex} className={activeEntryIndices.has(entry.entryIndex) ? "active" : undefined}>
                <td>{entry.entryIndex}</td>
                <td>
                  {entry.startUtc} → {entry.endUtc}
                </td>
                <td>{entry.beamIds.join(", ")}</td>
                <td>
                  {entry.terminals
                    .map((terminal) => `${terminal.terminalId} (${terminal.share ?? "—"}, ${scaled(terminal.demandBps, { factor: 1e6, unit: "Mbps", digits: 0 })})`)
                    .join(", ")}
                </td>
                <td>{entry.interferenceMode}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
