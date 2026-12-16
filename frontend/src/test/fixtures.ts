import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import type { ApiClient } from "../api/client";
import type { PlanView, ValidationReport, Violation } from "../api/types";

export const PLAN_VIEW: PlanView = {
  offsets_s: [0, 10, 20],
  nodes: [
    { node_id: "sat1", kind: "satellite", subtype: "transparent", lat_deg: [0, 1, 2], lon_deg: [10, 10, 10], alt_m: [1.05e6, 1.05e6, 1.05e6] },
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
            { beam_id: "b1", rank: 0, nodes: ["gw1", "sat1", "ut1"] },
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
