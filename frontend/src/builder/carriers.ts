import type { JsonObject } from "../api/types";
import { objectList, removeAt, uniqueId } from "./json";

export function carriers(scenario: JsonObject): JsonObject[] {
  return objectList(scenario, "carriers");
}

/** Scenario with a copy of the last carrier (or a Ka-band default) under a new id. */
export function addCarrier(scenario: JsonObject): JsonObject {
  const list = carriers(scenario);
  const table = objectList(scenario, "modcod_tables")[0]?.id ?? "dvbs2x";
  const template = list.at(-1) ?? { center_frequency_hz: 19.5e9, bandwidth_hz: 250e6, rolloff: 0.1, modcod_table_id: table };
  const id = uniqueId("c", list.map((carrier) => String(carrier.id)));
  return { ...scenario, carriers: [...list, { ...template, id }] };
}

/** Scenario without carrier ``index``; plan entries that use it are left for the validator to report. */
export function removeCarrier(scenario: JsonObject, index: number): JsonObject {
  return { ...scenario, carriers: removeAt(carriers(scenario), index) };
}

/** Scenario and plan with carrier ``from`` renamed ``to``; unchanged when ``to`` is empty or already taken. */
export function renameCarrier(
  { scenario, plan }: { scenario: JsonObject; plan: JsonObject },
  { from, to }: { from: string; to: string },
): { scenario: JsonObject; plan: JsonObject } {
  const ids = carriers(scenario).map((carrier) => carrier.id);
  if (to === "" || to === from || ids.includes(to)) {
    return { scenario, plan };
  }
  return {
    scenario: { ...scenario, carriers: carriers(scenario).map((carrier) => (carrier.id === from ? { ...carrier, id: to } : carrier)) },
    plan: { ...plan, entries: objectList(plan, "entries").map((entry) => (entry.carrier_id === from ? { ...entry, carrier_id: to } : entry)) },
  };
}

export function modcodTableIds(scenario: JsonObject): string[] {
  return objectList(scenario, "modcod_tables").map((table) => String(table.id));
}
