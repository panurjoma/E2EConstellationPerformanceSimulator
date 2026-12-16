import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import type { ApiClient } from "../api/client";
import type { PlanView, ValidationReport, Violation } from "../api/types";

export const PLAN_VIEW: PlanView = {
  offsets_s: [0, 10, 20],
  nodes: [
    {
      node_id: "sat1",
      kind: "satellite",
      subtype: "transparent",
      lat_deg: [0, 1, 2],
      lon_deg: [10, 10, 10],
      alt_m: [1.05e6, 1.05e6, 1.05e6],
      orbit: { lat_deg: [0, 30, 0], lon_deg: [170, -170, -150], alt_m: [1.05e6, 1.06e6, 1.05e6] },
    },
    { node_id: "gw1", kind: "gateway", subtype: "rf_gateway", lat_deg: [2, 2, 2], lon_deg: [1.5, 1.5, 1.5], alt_m: [0, 0, 0] },
    { node_id: "ut1", kind: "user_terminal", subtype: "fixed_dish", lat_deg: [6, 6, 6], lon_deg: [0.3, 0.3, 0.3], alt_m: [0, 0, 0] },
    { node_id: "ut2", kind: "user_terminal", subtype: "maritime_mobile", lat_deg: [8, null, 8], lon_deg: [-0.5, null, -0.4], alt_m: [0, null, 0] },
  ],
  entries: [
    {
      entry_index: 0,
      carrier_id: "c1",
      steps: [0, 1],
      terminals: [
        {
          terminal_id: "ut1",
          paths: [
            {
              beam_id: "b1",
              rank: 0,
              nodes: ["gw1", "sat1", "ut1"],
              hops: [
                {
                  tx: "gw1",
                  rx: "sat1",
                  link_class: "feeder_uplink",
                  technology: "rf",
                  tx_interface: { port: "feeder", technology: "rf", antenna_type: "parabolic", band: "Ka" },
                  rx_interface: { port: "feeder", technology: "rf", antenna_type: null, band: "Ka" },
                },
                { tx: "sat1", rx: "ut1", error: "sat1 has no user port" },
              ],
            },
            { beam_id: "b1", rank: 1, nodes: ["gw1", "sat1", "ut1"] },
          ],
        },
        { terminal_id: "ut2", paths: [{ beam_id: "b1", rank: 0, nodes: ["gw1", "sat1", "ut2"] }] },
      ],
    },
    {
      entry_index: 1,
      carrier_id: "c2",
      steps: [1, 2],
      terminals: [{ terminal_id: "ut2", paths: [{ beam_id: "b2", rank: 0, nodes: ["gw1", "sat1", "ut2"] }] }],
    },
  ],
};

/** ``PLAN_VIEW`` plus a second satellite and an entry of carrier c3 relayed over an optical ISL (sat1 → sat2). */
export const ISL_VIEW: PlanView = {
  ...PLAN_VIEW,
  nodes: [
    ...PLAN_VIEW.nodes,
    { node_id: "sat2", kind: "satellite", subtype: "regenerative", lat_deg: [0, 0, 0], lon_deg: [20, 20, 20], alt_m: [1.05e6, 1.05e6, 1.05e6] },
  ],
  entries: [
    ...PLAN_VIEW.entries,
    {
      entry_index: 2,
      carrier_id: "c3",
      steps: [0],
      terminals: [
        {
          terminal_id: "ut1",
          paths: [
            {
              beam_id: "b3",
              rank: 0,
              nodes: ["gw1", "sat1", "sat2", "ut1"],
              hops: [
                { tx: "gw1", rx: "sat1" },
                {
                  tx: "sat1",
                  rx: "sat2",
                  link_class: "ISL",
                  technology: "optical",
                  tx_interface: { port: "optical", technology: "optical", wavelength_nm: 1550, data_rate_bps: 1e10 },
                  rx_interface: { port: "optical", technology: "optical", wavelength_nm: 1550 },
                },
              ],
            },
          ],
        },
      ],
    },
  ],
};

export function violation(overrides: Partial<Violation>): Violation {
  return {
    tier: 0,
    rule: "unknown_node",
    element: "entry 0",
    message: "node x is not in the scenario",
    entry_index: null,
    first_step: null,
    step_count: null,
    measured: null,
    limit: null,
    ...overrides,
  };
}

export const VALID_REPORT: ValidationReport = {
  valid: true,
  violations: [
    violation({ tier: 2, rule: "power_budget", element: "sat1 user", message: "over budget", first_step: 0, step_count: 3, measured: 240, limit: 200 }),
  ],
  counts: { power_budget: 1 },
};

// Vitest runs from the frontend folder.
export const EXAMPLES_DIR = resolve(process.cwd(), "public/examples");

/** ``fetch`` stand-in that serves the bundled example files (``.../examples/<example>/<file>``) from disk. */
export function exampleFetch(input: string): Promise<Response> {
  const [example, name] = input.split("/").slice(-2) as [string, string];
  try {
    return Promise.resolve(new Response(readFileSync(resolve(EXAMPLES_DIR, example, name), "utf8"), { status: 200 }));
  } catch {
    return Promise.resolve(new Response("", { status: 404 }));
  }
}

export function fakeClient(overrides: Partial<ApiClient> = {}): ApiClient {
  return {
    health: () => Promise.resolve({ status: "ok", version: "test" }),
    validate: () => Promise.resolve(VALID_REPORT),
    planView: () => Promise.resolve(PLAN_VIEW),
    ...overrides,
  };
}
