import type { JsonObject } from "../api/types";
import { numberOrNull, objects, stringOr } from "./carriers";

export interface SatelliteSummary {
  id: string;
  altitudeM: number | null;
  inclinationDeg: number | null;
  raanDeg: number | null;
  argLatitudeDeg: number | null;
  payload: string;
  /** Short payload interfaces, for example ``user Ka phased_array``, ``optical 1550 nm``. */
  interfaces: string[];
}

export interface OrbitalPlane {
  /** RAAN rounded to 0.01 degrees; ``null`` groups satellites without one. */
  raanDeg: number | null;
  inclinationDeg: number | null;
  satellites: SatelliteSummary[];
}

function rfInterface(label: string, antenna: unknown): string[] {
  if (typeof antenna !== "object" || antenna === null) {
    return [];
  }
  const { band, antenna_type: type } = antenna as JsonObject;
  return [[label, stringOr(band, "?"), stringOr(type, "")].join(" ").trim()];
}

function opticalInterface(terminal: unknown): string[] {
  if (typeof terminal !== "object" || terminal === null) {
    return [];
  }
  const wavelength = numberOrNull((terminal as JsonObject).wavelength_nm);
  return [wavelength === null ? "optical" : `optical ${wavelength} nm`];
}

export function satelliteSummary(node: JsonObject): SatelliteSummary {
  const orbit = typeof node.orbit === "object" && node.orbit !== null ? (node.orbit as JsonObject) : {};
  return {
    id: stringOr(node.id, "?"),
    altitudeM: numberOrNull(orbit.altitude_m),
    inclinationDeg: numberOrNull(orbit.inclination_deg),
    raanDeg: numberOrNull(orbit.raan_deg),
    argLatitudeDeg: numberOrNull(orbit.arg_latitude_deg),
    payload: stringOr(node.payload, "—"),
    interfaces: [...rfInterface("user", node.user_antenna), ...rfInterface("feeder", node.feeder_antenna), ...opticalInterface(node.optical_terminal)],
  };
}

/** Satellites of the scenario grouped by orbital plane (RAAN), planes by RAAN and satellites by argument of latitude. */
export function orbitalPlanes(scenario: JsonObject): OrbitalPlane[] {
  const satellites = objects(scenario.nodes)
    .filter((node) => node.kind === "satellite")
    .map(satelliteSummary);
  const planes = new Map<string, OrbitalPlane>();
  for (const satellite of satellites) {
    const raan = satellite.raanDeg === null ? null : Math.round(satellite.raanDeg * 100) / 100;
    const key = String(raan);
    const plane = planes.get(key) ?? { raanDeg: raan, inclinationDeg: satellite.inclinationDeg, satellites: [] };
    plane.satellites.push(satellite);
    planes.set(key, plane);
  }
  const order = (value: number | null) => value ?? Number.POSITIVE_INFINITY;
  return [...planes.values()]
    .sort((first, second) => order(first.raanDeg) - order(second.raanDeg))
    .map((plane) => ({ ...plane, satellites: plane.satellites.sort((a, b) => order(a.argLatitudeDeg) - order(b.argLatitudeDeg)) }));
}
