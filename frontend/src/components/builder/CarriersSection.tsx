import { carriers, addCarrier, modcodTableIds, removeCarrier, renameCarrier } from "../../builder/carriers";
import type { SectionProps } from "../../builder/draft";
import { CARRIER_FIELDS, TIME_BASE_FIELDS } from "../../builder/fields";
import { setIn } from "../../builder/json";
import { CommitInput, FieldGrid } from "./FieldGrid";

/** Time base and RF carriers of the draft. */
export function CarriersSection({ draft, onChange }: SectionProps) {
  const { scenario, plan, time_base: timeBase } = draft;
  const tables = modcodTableIds(scenario);
  return (
    <div className="builder-section">
      <FieldGrid label="Time base" fields={TIME_BASE_FIELDS} value={timeBase} onChange={(key, value) => onChange({ ...draft, time_base: setIn(timeBase, [key], value) })} />
      {carriers(scenario).map((carrier, index) => {
        const id = String(carrier.id);
        return (
          <div key={index} className="builder-card" aria-label={`Carrier ${id}`}>
            <div className="builder-card-head">
              <label>
                Carrier id <CommitInput label={`Carrier ${id} id`} value={id} onCommit={(to) => onChange({ ...draft, ...renameCarrier({ scenario, plan }, { from: id, to }) })} />
              </label>
              <button type="button" onClick={() => onChange({ ...draft, scenario: removeCarrier(scenario, index) })}>
                Remove carrier {id}
              </button>
            </div>
            <FieldGrid
              label={`Carrier ${id}`}
              fields={CARRIER_FIELDS}
              value={carrier}
              options={{ modcod_table_id: tables }}
              onChange={(key, value) => onChange({ ...draft, scenario: setIn(scenario, ["carriers", index, key], value) })}
            />
          </div>
        );
      })}
      <button type="button" onClick={() => onChange({ ...draft, scenario: addCarrier(scenario) })}>
        Add carrier
      </button>
    </div>
  );
}
