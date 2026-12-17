import { useState } from "react";

import type { JsonObject } from "../../api/types";
import type { SectionProps } from "../../builder/draft";
import { ORBIT_FIELDS, WALKER_FIELDS } from "../../builder/fields";
import { isObject, setIn, uniqueId } from "../../builder/json";
import { nodeIds, nodes, removeNode } from "../../builder/nodes";
import { inferWalker, replaceSatellites, walkerIssue, walkerSatellites, type WalkerParams } from "../../builder/walker";
import { FieldGrid, FieldInput } from "./FieldGrid";

/** Walker generator (replaces every satellite) and the orbit of each satellite. */
export function ConstellationSection({ draft, onChange }: SectionProps) {
  const { scenario } = draft;
  const [params, setParams] = useState<WalkerParams>(() => inferWalker(scenario));
  const satelliteIds = nodeIds(scenario, "satellite");
  const [templateId, setTemplateId] = useState<string | null>(null);
  const template = templateId !== null && satelliteIds.includes(templateId) ? templateId : (satelliteIds[0] ?? null);
  const issue = walkerIssue(params);
  const setScenario = (next: JsonObject) => onChange({ ...draft, scenario: next });
  const all = nodes(scenario);

  const generate = () => {
    const source = all.find((node) => node.id === template) ?? { payload: "transparent", user_antenna: null };
    const { id: _id, orbit: _orbit, ...payload } = source;
    setScenario(replaceSatellites(scenario, walkerSatellites(params, payload)));
  };

  const addSatellite = () => {
    const last = all.filter((node) => node.kind === "satellite").at(-1);
    if (last !== undefined) {
      setScenario({ ...scenario, nodes: [...all, { ...structuredClone(last), id: uniqueId("sat", satelliteIds) }] });
    }
  };

  return (
    <div className="builder-section">
      <div className="builder-card" aria-label="Walker generator">
        <FieldGrid
          label="Walker pattern"
          fields={WALKER_FIELDS}
          value={params as unknown as JsonObject}
          onChange={(key, value) => typeof value === "number" && setParams({ ...params, [key]: value })}
        />
        <div className="builder-card-head">
          <label>
            Payload template{" "}
            <select value={template ?? ""} onChange={(event) => setTemplateId(event.target.value)}>
              {satelliteIds.map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
          </label>
          <button type="button" disabled={issue !== null} onClick={generate}>
            Generate {issue === null ? params.planes * params.perPlane : ""} satellites
          </button>
          {issue !== null && <span className="error">{issue}</span>}
          <span className="muted">Replaces every satellite; plan paths through removed ids are reported by the validation.</span>
        </div>
      </div>
      <table className="satellite-table" aria-label="Satellite orbits">
        <thead>
          <tr>
            <th>Satellite</th>
            {ORBIT_FIELDS.map((spec) => (
              <th key={spec.key}>{spec.label}</th>
            ))}
            <th />
          </tr>
        </thead>
        <tbody>
          {all.map((node, index) =>
            node.kind !== "satellite" ? null : (
              <tr key={String(node.id)}>
                <th scope="row">{String(node.id)}</th>
                {ORBIT_FIELDS.map((spec) => (
                  <td key={spec.key}>
                    <FieldInput
                      spec={spec}
                      label={`${String(node.id)} ${spec.label}`}
                      value={isObject(node.orbit) ? node.orbit[spec.key] : undefined}
                      onChange={(value) => setScenario(setIn(scenario, ["nodes", index, "orbit", spec.key], value))}
                    />
                  </td>
                ))}
                <td>
                  <button type="button" aria-label={`Remove ${String(node.id)}`} onClick={() => setScenario(removeNode(scenario, String(node.id)))}>
                    ×
                  </button>
                </td>
              </tr>
            ),
          )}
        </tbody>
      </table>
      <button type="button" disabled={satelliteIds.length === 0} onClick={addSatellite}>
        Add satellite
      </button>
    </div>
  );
}
