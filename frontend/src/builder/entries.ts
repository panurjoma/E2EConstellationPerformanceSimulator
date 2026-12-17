import type { JsonObject } from "../api/types";
import { insertAt, isObject, objectList, removeAt, uniqueId } from "./json";
import { nodeIds, nodes } from "./nodes";

/** A terminal's path: nodes in signal-flow order and the transmit power of each hop (ADR-E2EPS-021, 040). */
export interface PathDraft {
  nodes: string[];
  tx_power_w: number[];
  interference?: unknown;
}

export interface RouteRef {
  beamIndex: number;
  routeIndex: number;
  beamId: string;
}

export const DEFAULT_DEMAND_BPS = 100e6;

export function entries(plan: JsonObject): JsonObject[] {
  return objectList(plan, "entries");
}

function withEntries(plan: JsonObject, next: JsonObject[]): JsonObject {
  return { ...plan, entries: next };
}

function mapEntry(plan: JsonObject, index: number, update: (entry: JsonObject) => JsonObject): JsonObject {
  return withEntries(
    plan,
    entries(plan).map((entry, position) => (position === index ? update(entry) : entry)),
  );
}

function kindOf(scenario: JsonObject, id: string): { kind: unknown; subtype: unknown } {
  const node = nodes(scenario).find((item) => item.id === id);
  return { kind: node?.kind, subtype: node?.subtype };
}

/** Example power for a new hop: 1 W on optical hops, 80 W from a gateway, 30 W from a satellite, 3 W from a terminal. */
export function defaultHopPower(scenario: JsonObject, { tx, rx }: { tx: string; rx: string }): number {
  const sender = kindOf(scenario, tx);
  const receiver = kindOf(scenario, rx);
  const optical =
    sender.subtype === "optical_ground_station" ||
    receiver.subtype === "optical_ground_station" ||
    (sender.kind === "satellite" && receiver.kind === "satellite");
  if (optical) {
    return 1;
  }
  return sender.kind === "gateway" ? 80 : sender.kind === "satellite" ? 30 : 3;
}

/** Forward path gateway → satellite → terminal from the first gateway and satellite of the scenario. */
export function defaultPath(scenario: JsonObject, terminalId: string): PathDraft {
  const gateway = nodeIds(scenario, "gateway")[0];
  const satellite = nodeIds(scenario, "satellite")[0];
  const pathNodes = [gateway, satellite, terminalId].filter((id): id is string => id !== undefined);
  const hops = pathNodes.slice(1).map((rx, hop) => defaultHopPower(scenario, { tx: pathNodes[hop] ?? "", rx }));
  return { nodes: pathNodes, tx_power_w: hops };
}

/** A new entry over the whole window for the first carrier and user terminal of the scenario, in beam ``b1``. */
export function newEntry({ scenario, timeBase }: { scenario: JsonObject; timeBase: JsonObject }): JsonObject {
  const carrier = objectList(scenario, "carriers")[0];
  const terminalId = nodeIds(scenario, "user_terminal")[0] ?? "ut1";
  const epoch = String(timeBase.epoch_utc ?? "");
  const window = typeof timeBase.window_s === "number" ? timeBase.window_s : 0;
  const start = Date.parse(epoch);
  const end = Number.isFinite(start) ? new Date(start + window * 1000).toISOString().replace(".000Z", "Z") : epoch;
  return {
    carrier_id: String(carrier?.id ?? "c1"),
    start_utc: epoch,
    end_utc: end,
    terminals: [{ terminal_id: terminalId, share: 1, demand_bps: DEFAULT_DEMAND_BPS }],
    beams: [{ beam_id: "b1", routes: [{ terminal_id: terminalId, path: defaultPath(scenario, terminalId) }] }],
  };
}

export function addEntry(plan: JsonObject, entry: JsonObject): JsonObject {
  return withEntries(plan, [...entries(plan), entry]);
}

export function removeEntry(plan: JsonObject, index: number): JsonObject {
  return withEntries(plan, removeAt(entries(plan), index));
}

export function setEntryField(plan: JsonObject, index: number, key: string, value: unknown): JsonObject {
  return mapEntry(plan, index, (entry) => ({ ...entry, [key]: value }));
}

/** Terminal ids of an entry's assignments. */
export function entryTerminals(entry: JsonObject): string[] {
  return objectList(entry, "terminals").map((terminal) => String(terminal.terminal_id));
}

/** Where terminal ``terminalId`` is routed in ``entry``, or ``null``. */
export function findRoute(entry: JsonObject, terminalId: string): RouteRef | null {
  const beams = objectList(entry, "beams");
  for (const [beamIndex, beam] of beams.entries()) {
    const routeIndex = objectList(beam, "routes").findIndex((route) => route.terminal_id === terminalId);
    if (routeIndex >= 0) {
      return { beamIndex, routeIndex, beamId: String(beam.beam_id) };
    }
  }
  return null;
}

/** The path of terminal ``terminalId`` in ``entry``, as a draft. */
export function routePath(entry: JsonObject, terminalId: string): PathDraft | null {
  const ref = findRoute(entry, terminalId);
  if (ref === null) {
    return null;
  }
  const route = objectList(objectList(entry, "beams")[ref.beamIndex], "routes")[ref.routeIndex];
  const path = isObject(route?.path) ? route.path : {};
  return {
    nodes: Array.isArray(path.nodes) ? path.nodes.map(String) : [],
    tx_power_w: Array.isArray(path.tx_power_w) ? path.tx_power_w.map(Number) : [],
    ...(path.interference !== undefined ? { interference: path.interference } : {}),
  };
}

/** Entry without empty beams (a beam needs at least one route). */
function pruneBeams(entry: JsonObject): JsonObject {
  return { ...entry, beams: objectList(entry, "beams").filter((beam) => objectList(beam, "routes").length > 0) };
}

/** Entry with ``route`` added to beam ``beamId``, created when missing. */
function addRoute(entry: JsonObject, beamId: string, route: JsonObject): JsonObject {
  const beams = objectList(entry, "beams");
  const index = beams.findIndex((beam) => beam.beam_id === beamId);
  if (index < 0) {
    return { ...entry, beams: [...beams, { beam_id: beamId, routes: [route] }] };
  }
  return { ...entry, beams: beams.map((beam, position) => (position === index ? { ...beam, routes: [...objectList(beam, "routes"), route] } : beam)) };
}

/** Entry without the route of ``terminalId``, and the removed route. */
function takeRoute(entry: JsonObject, terminalId: string): { entry: JsonObject; route: JsonObject | null } {
  const route = objectList(entry, "beams")
    .flatMap((beam) => objectList(beam, "routes"))
    .find((item) => item.terminal_id === terminalId);
  const beams = objectList(entry, "beams").map((beam) => ({
    ...beam,
    routes: objectList(beam, "routes").filter((item) => item.terminal_id !== terminalId),
  }));
  return { entry: pruneBeams({ ...entry, beams }), route: route ?? null };
}

/** Entry ``index`` with a new terminal (first unassigned user terminal) at zero share, routed in its first beam. */
export function addTerminal(plan: JsonObject, index: number, scenario: JsonObject): JsonObject {
  return mapEntry(plan, index, (entry) => {
    const assigned = entryTerminals(entry);
    const terminalId = nodeIds(scenario, "user_terminal").find((id) => !assigned.includes(id)) ?? uniqueId("ut", assigned);
    const beamId = String(objectList(entry, "beams")[0]?.beam_id ?? "b1");
    const terminals = [...objectList(entry, "terminals"), { terminal_id: terminalId, share: 0, demand_bps: DEFAULT_DEMAND_BPS }];
    return addRoute({ ...entry, terminals }, beamId, { terminal_id: terminalId, path: defaultPath(scenario, terminalId) });
  });
}

export function removeTerminal(plan: JsonObject, index: number, terminalId: string): JsonObject {
  return mapEntry(plan, index, (entry) => {
    const terminals = objectList(entry, "terminals").filter((terminal) => terminal.terminal_id !== terminalId);
    return takeRoute({ ...entry, terminals }, terminalId).entry;
  });
}

/** Share or demand of a terminal assignment. */
export function setTerminalField(plan: JsonObject, index: number, terminalId: string, key: "share" | "demand_bps", value: number): JsonObject {
  return mapEntry(plan, index, (entry) => ({
    ...entry,
    terminals: objectList(entry, "terminals").map((terminal) => (terminal.terminal_id === terminalId ? { ...terminal, [key]: value } : terminal)),
  }));
}

/** Entry with terminal ``from`` replaced by ``to`` in its assignment, route and path endpoint. */
export function replaceTerminal(plan: JsonObject, index: number, { from, to }: { from: string; to: string }): JsonObject {
  const swap = (value: unknown) => (value === from ? to : value);
  return mapEntry(plan, index, (entry) => ({
    ...entry,
    terminals: objectList(entry, "terminals").map((terminal) => ({ ...terminal, terminal_id: swap(terminal.terminal_id) })),
    beams: objectList(entry, "beams").map((beam) => ({
      ...beam,
      routes: objectList(beam, "routes").map((route) => {
        if (route.terminal_id !== from) {
          return route;
        }
        const path = isObject(route.path) ? route.path : {};
        const pathNodes = Array.isArray(path.nodes) ? path.nodes.map(swap) : [];
        return { ...route, terminal_id: to, path: { ...path, nodes: pathNodes } };
      }),
    })),
  }));
}

/** Entry with the route of ``terminalId`` moved to beam ``beamId`` (created when new; emptied beams removed). */
export function moveRoute(plan: JsonObject, index: number, terminalId: string, beamId: string): JsonObject {
  if (beamId === "") {
    return plan;
  }
  return mapEntry(plan, index, (entry) => {
    const { entry: rest, route } = takeRoute(entry, terminalId);
    return route === null ? entry : addRoute(rest, beamId, route);
  });
}

/** Entry with the path of ``terminalId`` replaced by ``update(path)``. */
export function updatePath(plan: JsonObject, index: number, terminalId: string, update: (path: PathDraft) => PathDraft): JsonObject {
  return mapEntry(plan, index, (entry) => {
    const ref = findRoute(entry, terminalId);
    const path = routePath(entry, terminalId);
    if (ref === null || path === null) {
      return entry;
    }
    const beams = objectList(entry, "beams").map((beam, beamIndex) =>
      beamIndex !== ref.beamIndex
        ? beam
        : {
            ...beam,
            routes: objectList(beam, "routes").map((route, routeIndex) => (routeIndex === ref.routeIndex ? { ...route, path: update(path) } : route)),
          },
    );
    return { ...entry, beams };
  });
}

/** Path with node ``position`` set to ``nodeId``; interference deltas stay with their positions. */
export function setPathNode(path: PathDraft, position: number, nodeId: string): PathDraft {
  return { ...path, nodes: path.nodes.map((node, index) => (index === position ? nodeId : node)) };
}

function withoutInterference({ interference: _interference, ...path }: PathDraft): PathDraft {
  return path;
}

/** Path with ``nodeId`` inserted after ``position``; the new hop copies the power of the hop it splits. */
export function insertPathNode(path: PathDraft, position: number, nodeId: string): PathDraft {
  const hop = Math.max(Math.min(position, path.tx_power_w.length - 1), 0);
  return withoutInterference({
    ...path,
    nodes: insertAt(path.nodes, position + 1, nodeId),
    tx_power_w: insertAt(path.tx_power_w, hop + 1, path.tx_power_w[hop] ?? 1),
  });
}

/** Path without node ``position`` (at least two nodes stay); the merged hop keeps the power of the hop before it. */
export function removePathNode(path: PathDraft, position: number): PathDraft {
  if (path.nodes.length <= 2) {
    return path;
  }
  const hop = Math.min(position, path.tx_power_w.length - 1);
  return withoutInterference({ ...path, nodes: removeAt(path.nodes, position), tx_power_w: removeAt(path.tx_power_w, hop) });
}

/**
 * Node ids offered at ``position`` of ``path``: gateways and user terminals at the ends, satellites and gateways
 * (ground relays) inside, since a hop between two ground nodes is not supported. The current node is always kept.
 */
export function pathNodeChoices(scenario: JsonObject, path: PathDraft, position: number): string[] {
  const end = position === 0 || position === path.nodes.length - 1;
  const ids = end ? [...nodeIds(scenario, "gateway"), ...nodeIds(scenario, "user_terminal")] : [...nodeIds(scenario, "satellite"), ...nodeIds(scenario, "gateway")];
  const current = path.nodes[position];
  return current === undefined || ids.includes(current) ? ids : [current, ...ids];
}

/** First node of the scenario not in the path, preferring satellites (the usual node to insert). */
export function nextPathNode(scenario: JsonObject, path: PathDraft): string {
  const used = new Set(path.nodes);
  const ordered = [...nodeIds(scenario, "satellite"), ...nodeIds(scenario, "gateway"), ...nodeIds(scenario, "user_terminal")];
  return ordered.find((id) => !used.has(id)) ?? ordered[0] ?? "";
}

/**
 * Entry with hop ``hop`` of ``terminalId``'s path at ``watts``. A link shared by several paths of one entry is one
 * signal with one transmit power (ADR-E2EPS-021), so every path over the same link gets it.
 */
export function setHopPower(plan: JsonObject, index: number, { terminalId, hop, watts }: { terminalId: string; hop: number; watts: number }): JsonObject {
  const entry = entries(plan)[index];
  const path = entry ? routePath(entry, terminalId) : null;
  const tx = path?.nodes[hop];
  const rx = path?.nodes[hop + 1];
  if (entry === undefined || tx === undefined || rx === undefined) {
    return plan;
  }
  let next = plan;
  for (const other of entryTerminals(entry)) {
    next = updatePath(next, index, other, (draft) => ({
      ...draft,
      tx_power_w: draft.tx_power_w.map((power, position) => (draft.nodes[position] === tx && draft.nodes[position + 1] === rx ? watts : power)),
    }));
  }
  return next;
}

/** Beam ids of an entry. */
export function beamIds(entry: JsonObject): string[] {
  return objectList(entry, "beams").map((beam) => String(beam.beam_id));
}
