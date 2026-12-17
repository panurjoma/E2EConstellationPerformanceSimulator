import { useState } from "react";

import { carriers } from "../../builder/carriers";
import type { SectionProps } from "../../builder/draft";
import {
  addEntry,
  addTerminal,
  beamIds,
  entries,
  findRoute,
  moveRoute,
  newEntry,
  removeEntry,
  removeTerminal,
  replaceTerminal,
  routePath,
  setEntryField,
  setHopPower,
  setTerminalField,
  updatePath,
} from "../../builder/entries";
import type { FieldSpec } from "../../builder/fields";
import { objectList, uniqueId } from "../../builder/json";
import { nodeIds } from "../../builder/nodes";
import { offsetSeconds, utcAt } from "../../builder/time";
import { FieldInput } from "./FieldGrid";
import { RouteEditor } from "./RouteEditor";

const OFFSET: FieldSpec = { key: "offset", label: "Offset (s)", type: "number" };
const SHARE: FieldSpec = { key: "share", label: "Share", type: "number" };
const DEMAND: FieldSpec = { key: "demand_bps", label: "Demand (Mbps)", type: "number", scale: 1e6 };
const NEW_BEAM = "__new_beam__";

/** Plan entries: carrier, interval as offsets from the epoch, terminals with share and demand, and their paths. */
export function EntriesSection({ draft, onChange }: SectionProps) {
  const { scenario, plan, time_base: timeBase } = draft;
  const list = entries(plan);
  const [selected, setSelected] = useState(0);
  const index = Math.min(selected, Math.max(list.length - 1, 0));
  const entry = list[index];
  const epoch = String(timeBase.epoch_utc ?? "");
  const carrierIds = carriers(scenario).map((carrier) => String(carrier.id));
  const terminals = nodeIds(scenario, "user_terminal");
  const setPlan = (next: typeof plan) => onChange({ ...draft, plan: next });

  const setTime = (key: "start_utc" | "end_utc", seconds: unknown) => {
    const utc = typeof seconds === "number" ? utcAt(epoch, seconds) : null;
    if (utc !== null) {
      setPlan(setEntryField(plan, index, key, utc));
    }
  };

  return (
    <div className="builder-section">
      <div className="builder-card-head">
        <label>
          Entry{" "}
          <select value={index} onChange={(event) => setSelected(Number(event.target.value))}>
            {list.map((item, position) => (
              <option key={position} value={position}>
                {`#${position + 1} ${String(item.carrier_id)} ${offsetSeconds(epoch, String(item.start_utc)) ?? "?"}–${offsetSeconds(epoch, String(item.end_utc)) ?? "?"} s`}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={() => {
            setPlan(addEntry(plan, newEntry({ scenario, timeBase })));
            setSelected(list.length);
          }}
        >
          Add entry
        </button>
        <button type="button" disabled={entry === undefined} onClick={() => setPlan(removeEntry(plan, index))}>
          Remove entry
        </button>
      </div>
      {entry !== undefined && (
        <div className="builder-card" aria-label={`Entry ${index + 1}`}>
          <div className="field-grid">
            <label>
              <span>Carrier</span>
              <FieldInput
                spec={{ key: "carrier_id", label: "Carrier", type: "select" }}
                label="Entry carrier"
                value={entry.carrier_id}
                options={carrierIds}
                onChange={(value) => setPlan(setEntryField(plan, index, "carrier_id", value))}
              />
            </label>
            <label>
              <span>Start (s)</span>
              <FieldInput spec={OFFSET} label="Entry start (s)" value={offsetSeconds(epoch, String(entry.start_utc))} onChange={(value) => setTime("start_utc", value)} />
            </label>
            <label>
              <span>End (s)</span>
              <FieldInput spec={OFFSET} label="Entry end (s)" value={offsetSeconds(epoch, String(entry.end_utc))} onChange={(value) => setTime("end_utc", value)} />
            </label>
          </div>
          {objectList(entry, "terminals").map((assignment) => {
            const terminalId = String(assignment.terminal_id);
            const path = routePath(entry, terminalId);
            const beams = beamIds(entry);
            const choices = terminals.includes(terminalId) ? terminals : [terminalId, ...terminals];
            return (
              <div key={terminalId} className="terminal-route" aria-label={`Terminal ${terminalId}`}>
                <div className="field-grid">
                  <label>
                    <span>Terminal</span>
                    <select aria-label={`${terminalId} terminal`} value={terminalId} onChange={(event) => setPlan(replaceTerminal(plan, index, { from: terminalId, to: event.target.value }))}>
                      {choices.map((id) => (
                        <option key={id} value={id}>
                          {id}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    <span>Beam</span>
                    <select
                      aria-label={`${terminalId} beam`}
                      value={findRoute(entry, terminalId)?.beamId ?? ""}
                      onChange={(event) => {
                        const beamId = event.target.value === NEW_BEAM ? uniqueId("b", beams) : event.target.value;
                        setPlan(moveRoute(plan, index, terminalId, beamId));
                      }}
                    >
                      {beams.map((beam) => (
                        <option key={beam} value={beam}>
                          {beam}
                        </option>
                      ))}
                      <option value={NEW_BEAM}>New beam</option>
                    </select>
                  </label>
                  <label>
                    <span>Share</span>
                    <FieldInput
                      spec={SHARE}
                      label={`${terminalId} share`}
                      value={assignment.share}
                      onChange={(value) => typeof value === "number" && setPlan(setTerminalField(plan, index, terminalId, "share", value))}
                    />
                  </label>
                  <label>
                    <span>Demand (Mbps)</span>
                    <FieldInput
                      spec={DEMAND}
                      label={`${terminalId} demand (Mbps)`}
                      value={assignment.demand_bps}
                      onChange={(value) => typeof value === "number" && setPlan(setTerminalField(plan, index, terminalId, "demand_bps", value))}
                    />
                  </label>
                  <button type="button" onClick={() => setPlan(removeTerminal(plan, index, terminalId))}>
                    Remove {terminalId}
                  </button>
                </div>
                {path !== null && (
                  <RouteEditor
                    terminalId={terminalId}
                    path={path}
                    scenario={scenario}
                    onPath={(next) => setPlan(updatePath(plan, index, terminalId, () => next))}
                    onPower={(hop, watts) => setPlan(setHopPower(plan, index, { terminalId, hop, watts }))}
                  />
                )}
              </div>
            );
          })}
          <button type="button" onClick={() => setPlan(addTerminal(plan, index, scenario))}>
            Add terminal
          </button>
        </div>
      )}
    </div>
  );
}
