import type { JsonObject } from "../api/types";
import { isObject, objectList } from "./json";

/** Walker pattern: ``planes`` evenly spread over ``raanSpreadDeg`` (180 for a Star, 360 for a Delta) with phasing ``phasing``. */
export interface WalkerParams {
  planes: number;
  perPlane: number;
  altitudeM: number;
  inclinationDeg: number;
  raanStartDeg: number;
  raanSpreadDeg: number;
  phasing: number;
}

export interface OrbitElements {
  plane: number;
  index: number;
  raanDeg: number;
  argLatitudeDeg: number;
}

const DEFAULT_WALKER: WalkerParams = {
  planes: 4,
  perPlane: 6,
  altitudeM: 1_050_000,
  inclinationDeg: 89,
  raanStartDeg: 0,
  raanSpreadDeg: 180,
  phasing: 1,
};

/** Angle wrapped into ``[0, 360)``, rounded to 1e-9 degrees so generated values stay readable. */
export function wrapDegrees(angle: number): number {
  const wrapped = ((angle % 360) + 360) % 360;
  const rounded = Math.round(wrapped * 1e9) / 1e9;
  return rounded >= 360 ? 0 : rounded;
}

/** RAAN and argument of latitude of every satellite, plane by plane (``plane`` and ``index`` from 0). */
export function walkerElements({ planes, perPlane, raanStartDeg, raanSpreadDeg, phasing }: WalkerParams): OrbitElements[] {
  const total = planes * perPlane;
  const elements: OrbitElements[] = [];
  for (let plane = 0; plane < planes; plane += 1) {
    for (let index = 0; index < perPlane; index += 1) {
      elements.push({
        plane,
        index,
        raanDeg: wrapDegrees(raanStartDeg + (plane * raanSpreadDeg) / planes),
        argLatitudeDeg: wrapDegrees((index * 360) / perPlane + (plane * phasing * 360) / total),
      });
    }
  }
  return elements;
}

/** ``sat<plane><index>`` from 1 (as in the examples), zero-padded with a separator past 9 planes or satellites. */
export function satelliteId({ plane, index, planes, perPlane }: { plane: number; index: number; planes: number; perPlane: number }): string {
  if (planes <= 9 && perPlane <= 9) {
    return `sat${plane + 1}${index + 1}`;
  }
  const width = String(Math.max(planes, perPlane)).length;
  return `sat${String(plane + 1).padStart(width, "0")}_${String(index + 1).padStart(width, "0")}`;
}

/** Satellites of the pattern, each a copy of ``template`` (payload, interfaces, delays) with its id and orbit. */
export function walkerSatellites(params: WalkerParams, template: JsonObject): JsonObject[] {
  return walkerElements(params).map(({ plane, index, raanDeg, argLatitudeDeg }) => ({
    ...structuredClone(template),
    id: satelliteId({ plane, index, planes: params.planes, perPlane: params.perPlane }),
    kind: "satellite",
    orbit: { altitude_m: params.altitudeM, inclination_deg: params.inclinationDeg, raan_deg: raanDeg, arg_latitude_deg: argLatitudeDeg },
  }));
}

/** Copy of the scenario whose satellites are ``satellites``, placed first; ground nodes keep their order. */
export function replaceSatellites(scenario: JsonObject, satellites: JsonObject[]): JsonObject {
  const ground = objectList(scenario, "nodes").filter((node) => node.kind !== "satellite");
  return { ...scenario, nodes: [...satellites, ...ground] };
}

function orbitOf(node: JsonObject): JsonObject {
  return isObject(node.orbit) ? node.orbit : {};
}

function numberAt(object: JsonObject, key: string, fallback: number): number {
  const value = object[key];
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

/** Walker parameters that best describe the scenario's satellites, as the generator's starting values. */
export function inferWalker(scenario: JsonObject): WalkerParams {
  const satellites = objectList(scenario, "nodes").filter((node) => node.kind === "satellite");
  const first = satellites[0];
  if (first === undefined) {
    return DEFAULT_WALKER;
  }
  const raans = [...new Set(satellites.map((node) => Math.round(numberAt(orbitOf(node), "raan_deg", 0) * 1e6) / 1e6))].sort((a, b) => a - b);
  const planes = raans.length;
  const perPlane = Math.max(1, Math.round(satellites.length / planes));
  const raanStartDeg = raans[0] ?? 0;
  const spacing = planes > 1 ? (raans[1] ?? 0) - raanStartDeg : 180;
  const leadArg = (raan: number | undefined) =>
    Math.min(
      ...satellites
        .filter((node) => Math.round(numberAt(orbitOf(node), "raan_deg", 0) * 1e6) / 1e6 === raan)
        .map((node) => numberAt(orbitOf(node), "arg_latitude_deg", 0)),
    );
  const phaseStep = planes > 1 ? leadArg(raans[1]) - leadArg(raans[0]) : 0;
  const phasing = Math.round((phaseStep * planes * perPlane) / 360);
  return {
    planes,
    perPlane,
    altitudeM: numberAt(orbitOf(first), "altitude_m", DEFAULT_WALKER.altitudeM),
    inclinationDeg: numberAt(orbitOf(first), "inclination_deg", DEFAULT_WALKER.inclinationDeg),
    raanStartDeg,
    raanSpreadDeg: planes > 1 ? Math.round(spacing * planes * 1e6) / 1e6 : 180,
    phasing: ((phasing % planes) + planes) % planes,
  };
}

export const MAX_WALKER_SATELLITES = 2000;

/** Why the pattern cannot be generated, or ``null`` when it can. */
export function walkerIssue({ planes, perPlane, altitudeM, inclinationDeg, phasing }: WalkerParams): string | null {
  if (!Number.isInteger(planes) || !Number.isInteger(perPlane) || planes < 1 || perPlane < 1) {
    return "planes and satellites per plane must be whole numbers from 1";
  }
  if (planes * perPlane > MAX_WALKER_SATELLITES) {
    return `at most ${MAX_WALKER_SATELLITES} satellites`;
  }
  if (!(altitudeM > 0) || !(inclinationDeg >= 0 && inclinationDeg <= 180)) {
    return "altitude must be positive and inclination within 0–180°";
  }
  if (!Number.isInteger(phasing) || phasing < 0 || phasing >= planes) {
    return "phasing F must be a whole number from 0 to planes − 1";
  }
  return null;
}
