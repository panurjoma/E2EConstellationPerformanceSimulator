import type { JsonObject } from "../api/types";
import { isObject, objectList, uniqueId } from "./json";

export type NodeKind = "satellite" | "gateway" | "user_terminal";
export type GatewaySubtype = "rf_gateway" | "optical_ground_station";
export type TerminalSubtype = "fixed_dish" | "fixed_phased_array" | "maritime_mobile";
/** Satellite interface slots: user and feeder RF antennas and the optical terminal (ADR-E2EPS-025). */
export type SatelliteInterface = "user_antenna" | "feeder_antenna" | "optical_terminal";

export const GATEWAY_SUBTYPES: readonly GatewaySubtype[] = ["rf_gateway", "optical_ground_station"];
export const TERMINAL_SUBTYPES: readonly TerminalSubtype[] = ["fixed_dish", "fixed_phased_array", "maritime_mobile"];
export const SATELLITE_INTERFACES: readonly SatelliteInterface[] = ["user_antenna", "feeder_antenna", "optical_terminal"];

/** Defaults of new interfaces, taken from the constellation example (Ka band, 1550 nm). */
export function defaultRfAntenna(role: "gateway" | "dish_terminal" | "phased_terminal" | "user_beam" | "feeder"): JsonObject {
  switch (role) {
    case "gateway":
    case "feeder":
      return { antenna_type: "dish", band: "Ka", tx_gain_dbi: 60, gt_db_per_k: 35, power_budget_w: 500, available_bandwidth_hz: 2e9 };
    case "dish_terminal":
      return { antenna_type: "dish", band: "Ka", tx_gain_dbi: 40, gt_db_per_k: 14, power_budget_w: 4 };
    case "phased_terminal":
      return { antenna_type: "phased_array", band: "Ka", tx_gain_dbi: 35, gt_db_per_k: 8, power_budget_w: 200 };
    case "user_beam":
      return { antenna_type: "phased_array", band: "Ka", tx_gain_dbi: 35, gt_db_per_k: 8, power_budget_w: 200, max_scan_deg: 62, available_bandwidth_hz: 1e9 };
  }
}

export function defaultOpticalTerminal(): JsonObject {
  return { wavelength_nm: 1550, data_rate_bps: 1e10, max_range_m: 6e6, tx_power_w: 1, tx_gain_db: 110, rx_gain_db: 110, rx_sensitivity_dbm: -40, count: 4 };
}

export function nodes(scenario: JsonObject): JsonObject[] {
  return objectList(scenario, "nodes");
}

export function nodeIds(scenario: JsonObject, kind?: NodeKind): string[] {
  return nodes(scenario)
    .filter((node) => kind === undefined || node.kind === kind)
    .map((node) => String(node.id));
}

/** Index of node ``id`` in ``scenario.nodes``, or -1. */
export function nodeIndex(scenario: JsonObject, id: string): number {
  return nodes(scenario).findIndex((node) => node.id === id);
}

export function newGateway(subtype: GatewaySubtype, taken: Iterable<string>): JsonObject {
  const base = { kind: "gateway", subtype, position: { lat_deg: 40, lon_deg: 0 } };
  return subtype === "rf_gateway"
    ? { id: uniqueId("gw", taken), ...base, rf_antenna: defaultRfAntenna("gateway") }
    : { id: uniqueId("ogs", taken), ...base, optical_terminal: { ...defaultOpticalTerminal(), max_range_m: 3.2e6 } };
}

function terminalAntenna(subtype: TerminalSubtype): JsonObject {
  return defaultRfAntenna(subtype === "fixed_dish" ? "dish_terminal" : "phased_terminal");
}

export function newTerminal(subtype: TerminalSubtype, taken: Iterable<string>): JsonObject {
  const terminal: JsonObject = {
    id: uniqueId("ut", taken),
    kind: "user_terminal",
    subtype,
    position: { lat_deg: 40, lon_deg: 0 },
    antenna: terminalAntenna(subtype),
  };
  return subtype === "maritime_mobile" ? { ...terminal, motion: { speed_mps: 10, heading_deg: 0 } } : terminal;
}

/** Gateway with ``subtype``: an RF gateway has only ``rf_antenna``, an optical station only ``optical_terminal``. */
export function withGatewaySubtype(gateway: JsonObject, subtype: GatewaySubtype): JsonObject {
  const { rf_antenna: rf, optical_terminal: optical, ...rest } = gateway;
  return subtype === "rf_gateway"
    ? { ...rest, subtype, rf_antenna: isObject(rf) ? rf : defaultRfAntenna("gateway") }
    : { ...rest, subtype, optical_terminal: isObject(optical) ? optical : defaultOpticalTerminal() };
}

/** Terminal with ``subtype``: fixed ones need the matching antenna type and no motion, maritime ones a motion. */
export function withTerminalSubtype(terminal: JsonObject, subtype: TerminalSubtype): JsonObject {
  const { motion, ...rest } = terminal;
  const antenna = isObject(terminal.antenna) ? terminal.antenna : terminalAntenna(subtype);
  const antennaType = subtype === "fixed_dish" ? "dish" : subtype === "fixed_phased_array" ? "phased_array" : antenna.antenna_type;
  const next: JsonObject = {
    ...rest,
    subtype,
    antenna: antenna.antenna_type === antennaType ? antenna : { ...terminalAntenna(subtype), band: antenna.band ?? "Ka" },
  };
  return subtype === "maritime_mobile" ? { ...next, motion: isObject(motion) ? motion : { speed_mps: 10, heading_deg: 0 } } : next;
}

/** Satellite with the interface ``slot`` added (default values) or removed. */
export function withSatelliteInterface(satellite: JsonObject, slot: SatelliteInterface, present: boolean): JsonObject {
  const { [slot]: current, ...rest } = satellite;
  if (!present) {
    return rest;
  }
  if (isObject(current)) {
    return satellite;
  }
  const value = slot === "optical_terminal" ? defaultOpticalTerminal() : defaultRfAntenna(slot === "user_antenna" ? "user_beam" : "feeder");
  return { ...rest, [slot]: value };
}

/** Payload, interfaces and node delays of ``source`` copied to every satellite; ids and orbits stay. */
export function copyPayloadToSatellites(scenario: JsonObject, sourceId: string): JsonObject {
  const source = nodes(scenario).find((node) => node.id === sourceId && node.kind === "satellite");
  if (source === undefined) {
    return scenario;
  }
  const { id: _id, orbit: _orbit, ...payload } = source;
  return {
    ...scenario,
    nodes: nodes(scenario).map((node) => (node.kind === "satellite" ? { ...structuredClone(payload), id: node.id, orbit: node.orbit } : node)),
  };
}

function renamePath(path: JsonObject, from: string, to: string): JsonObject {
  const list = Array.isArray(path.nodes) ? path.nodes : [];
  return { ...path, nodes: list.map((node) => (node === from ? to : node)) };
}

/** Plan with node ``from`` renamed ``to`` in every terminal assignment, route and path. */
export function renameNodeInPlan(plan: JsonObject, from: string, to: string): JsonObject {
  const rename = (value: unknown) => (value === from ? to : value);
  return {
    ...plan,
    entries: objectList(plan, "entries").map((entry) => ({
      ...entry,
      terminals: objectList(entry, "terminals").map((terminal) => ({ ...terminal, terminal_id: rename(terminal.terminal_id) })),
      beams: objectList(entry, "beams").map((beam) => ({
        ...beam,
        routes: objectList(beam, "routes").map((route) => ({
          ...route,
          terminal_id: rename(route.terminal_id),
          path: isObject(route.path) ? renamePath(route.path, from, to) : route.path,
        })),
      })),
    })),
  };
}

/** Scenario and plan with node ``from`` renamed ``to``; unchanged when ``to`` is empty or already taken. */
export function renameNode(
  { scenario, plan }: { scenario: JsonObject; plan: JsonObject },
  { from, to }: { from: string; to: string },
): { scenario: JsonObject; plan: JsonObject } {
  if (to === "" || to === from || nodeIds(scenario).includes(to)) {
    return { scenario, plan };
  }
  return {
    scenario: { ...scenario, nodes: nodes(scenario).map((node) => (node.id === from ? { ...node, id: to } : node)) },
    plan: renameNodeInPlan(plan, from, to),
  };
}

/** Scenario without node ``id``; plan references to it are left for the validator to report. */
export function removeNode(scenario: JsonObject, id: string): JsonObject {
  return { ...scenario, nodes: nodes(scenario).filter((node) => node.id !== id) };
}
