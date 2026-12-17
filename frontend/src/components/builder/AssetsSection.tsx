import { useState } from "react";

import type { JsonObject } from "../../api/types";
import type { SectionProps } from "../../builder/draft";
import {
  GROUND_NODE_FIELDS,
  MOTION_FIELDS,
  OPTICAL_FIELDS,
  POSITION_FIELDS,
  RF_ANTENNA_FIELDS,
  SATELLITE_NODE_FIELDS,
} from "../../builder/fields";
import { isObject, setIn, type JsonKey } from "../../builder/json";
import {
  copyPayloadToSatellites,
  GATEWAY_SUBTYPES,
  type GatewaySubtype,
  newGateway,
  newTerminal,
  nodeIds,
  nodeIndex,
  nodes,
  removeNode,
  renameNode,
  SATELLITE_INTERFACES,
  type SatelliteInterface,
  TERMINAL_SUBTYPES,
  type TerminalSubtype,
  withGatewaySubtype,
  withSatelliteInterface,
  withTerminalSubtype,
} from "../../builder/nodes";
import { CommitInput, FieldGrid } from "./FieldGrid";

const INTERFACE_LABELS: Record<SatelliteInterface, string> = {
  user_antenna: "User RF antenna",
  feeder_antenna: "Feeder RF antenna",
  optical_terminal: "Optical terminal",
};

const KIND_GROUPS = [
  { kind: "gateway", label: "Gateways" },
  { kind: "user_terminal", label: "User terminals" },
  { kind: "satellite", label: "Satellites" },
] as const;

/** Grids of a node's nested object ``key`` (antenna, terminal, position, motion), when present. */
function NestedGrid({ node, field, label, fields, onSet }: { node: JsonObject; field: string; label: string; fields: typeof POSITION_FIELDS; onSet: (path: JsonKey[], value: unknown) => void }) {
  const value = node[field];
  return isObject(value) ? <FieldGrid label={label} fields={fields} value={value} onChange={(key, next) => onSet([field, key], next)} /> : null;
}

/** Gateways, user terminals and satellite payloads: add, remove, rename, subtype and RF or optical interfaces. */
export function AssetsSection({ draft, onChange }: SectionProps) {
  const { scenario, plan } = draft;
  const ids = nodeIds(scenario);
  const [selected, setSelected] = useState<string | null>(null);
  const nodeId = selected !== null && ids.includes(selected) ? selected : (nodeIds(scenario, "gateway")[0] ?? ids[0] ?? null);
  const index = nodeId === null ? -1 : nodeIndex(scenario, nodeId);
  const node = nodes(scenario)[index];
  const setScenario = (next: JsonObject) => onChange({ ...draft, scenario: next });
  const setNode = (next: JsonObject) => setScenario(setIn(scenario, ["nodes", index], next));
  const onSet = (path: JsonKey[], value: unknown) => setScenario(setIn(scenario, ["nodes", index, ...path], value));
  const add = (created: JsonObject) => {
    setScenario({ ...scenario, nodes: [...nodes(scenario), created] });
    setSelected(String(created.id));
  };

  return (
    <div className="builder-section">
      <div className="builder-card-head">
        <label>
          Node{" "}
          <select value={nodeId ?? ""} onChange={(event) => setSelected(event.target.value)}>
            {KIND_GROUPS.map(({ kind, label }) => (
              <optgroup key={kind} label={label}>
                {nodeIds(scenario, kind).map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
        <button type="button" onClick={() => add(newGateway("rf_gateway", ids))}>
          Add RF gateway
        </button>
        <button type="button" onClick={() => add(newGateway("optical_ground_station", ids))}>
          Add optical station
        </button>
        <button type="button" onClick={() => add(newTerminal("fixed_dish", ids))}>
          Add terminal
        </button>
        <button type="button" disabled={node === undefined} onClick={() => nodeId !== null && setScenario(removeNode(scenario, nodeId))}>
          Remove node
        </button>
      </div>
      {node !== undefined && nodeId !== null && (
        <div className="builder-card" aria-label={`Node ${nodeId}`}>
          <div className="field-grid">
            <label>
              <span>Id</span>
              <CommitInput
                label="Node id"
                value={nodeId}
                onCommit={(to) => {
                  const renamed = renameNode({ scenario, plan }, { from: nodeId, to });
                  onChange({ ...draft, ...renamed });
                  setSelected(renamed.scenario === scenario ? nodeId : to);
                }}
              />
            </label>
            {node.kind === "gateway" && (
              <label>
                <span>Subtype</span>
                <select aria-label="Gateway subtype" value={String(node.subtype)} onChange={(event) => setNode(withGatewaySubtype(node, event.target.value as GatewaySubtype))}>
                  {GATEWAY_SUBTYPES.map((subtype) => (
                    <option key={subtype} value={subtype}>
                      {subtype}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {node.kind === "user_terminal" && (
              <label>
                <span>Subtype</span>
                <select aria-label="Terminal subtype" value={String(node.subtype)} onChange={(event) => setNode(withTerminalSubtype(node, event.target.value as TerminalSubtype))}>
                  {TERMINAL_SUBTYPES.map((subtype) => (
                    <option key={subtype} value={subtype}>
                      {subtype}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>
          {node.kind === "satellite" ? (
            <>
              <FieldGrid label="Satellite" fields={SATELLITE_NODE_FIELDS} value={node} onChange={(key, value) => onSet([key], value)} />
              <fieldset className="interface-toggles" aria-label="Interfaces">
                <legend>Interfaces</legend>
                {SATELLITE_INTERFACES.map((slot) => (
                  <label key={slot}>
                    <input type="checkbox" checked={isObject(node[slot])} onChange={(event) => setNode(withSatelliteInterface(node, slot, event.target.checked))} />{" "}
                    {INTERFACE_LABELS[slot]}
                  </label>
                ))}
                <button type="button" onClick={() => setScenario(copyPayloadToSatellites(scenario, nodeId))}>
                  Copy payload to all satellites
                </button>
              </fieldset>
              <NestedGrid node={node} field="user_antenna" label={INTERFACE_LABELS.user_antenna} fields={RF_ANTENNA_FIELDS} onSet={onSet} />
              <NestedGrid node={node} field="feeder_antenna" label={INTERFACE_LABELS.feeder_antenna} fields={RF_ANTENNA_FIELDS} onSet={onSet} />
              <NestedGrid node={node} field="optical_terminal" label={INTERFACE_LABELS.optical_terminal} fields={OPTICAL_FIELDS} onSet={onSet} />
            </>
          ) : (
            <>
              <NestedGrid node={node} field="position" label="Position" fields={POSITION_FIELDS} onSet={onSet} />
              <FieldGrid label="Ground node" fields={GROUND_NODE_FIELDS} value={node} onChange={(key, value) => onSet([key], value)} />
              <NestedGrid node={node} field="rf_antenna" label="RF antenna" fields={RF_ANTENNA_FIELDS} onSet={onSet} />
              <NestedGrid node={node} field="optical_terminal" label="Optical terminal" fields={OPTICAL_FIELDS} onSet={onSet} />
              <NestedGrid node={node} field="antenna" label="Terminal antenna" fields={RF_ANTENNA_FIELDS} onSet={onSet} />
              <NestedGrid node={node} field="motion" label="Motion" fields={MOTION_FIELDS} onSet={onSet} />
            </>
          )}
        </div>
      )}
    </div>
  );
}
