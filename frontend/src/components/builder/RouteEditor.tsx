import type { JsonObject } from "../../api/types";
import { type PathDraft, insertPathNode, nextPathNode, pathNodeChoices, removePathNode, setPathNode } from "../../builder/entries";
import type { FieldSpec } from "../../builder/fields";
import { FieldInput } from "./FieldGrid";

const POWER: FieldSpec = { key: "tx_power_w", label: "Power (W)", type: "number" };

export interface RouteEditorProps {
  terminalId: string;
  path: PathDraft;
  scenario: JsonObject;
  onPath: (next: PathDraft) => void;
  onPower: (hop: number, watts: number) => void;
}

/** Ordered node list of a terminal path (dropdowns limited to the node kinds valid at each position), a transmit power per hop, and node insert and remove buttons. */
export function RouteEditor({ terminalId, path, scenario, onPath, onPower }: RouteEditorProps) {
  return (
    <ol className="route-editor" aria-label={`Path of ${terminalId}`}>
      {path.nodes.map((node, position) => {
        const hopPower = path.tx_power_w[position];
        const choices = pathNodeChoices(scenario, path, position);
        return (
          <li key={position}>
            <select aria-label={`${terminalId} node ${position + 1}`} value={node} onChange={(event) => onPath(setPathNode(path, position, event.target.value))}>
              {choices.map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
            <button type="button" aria-label={`Insert a node after ${terminalId} node ${position + 1}`} onClick={() => onPath(insertPathNode(path, position, nextPathNode(scenario, path)))}>
              +
            </button>
            <button type="button" aria-label={`Remove ${terminalId} node ${position + 1}`} disabled={path.nodes.length <= 2} onClick={() => onPath(removePathNode(path, position))}>
              ×
            </button>
            {position < path.nodes.length - 1 && (
              <span className="hop">
                →{" "}
                <FieldInput
                  spec={POWER}
                  label={`${terminalId} hop ${position + 1} power (W)`}
                  value={hopPower}
                  onChange={(watts) => typeof watts === "number" && onPower(position, watts)}
                />{" "}
                W →
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
