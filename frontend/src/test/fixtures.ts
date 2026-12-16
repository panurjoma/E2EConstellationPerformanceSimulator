import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import type { ApiClient } from "../api/client";
import type { AssetUsageRecord, KpiRecord, PlanView, RunResult, TerminalStepSeries, ValidationReport, Violation } from "../api/types";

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

export function assetRecord(overrides: Partial<AssetUsageRecord>): AssetUsageRecord {
  return {
    node_kind: overrides.node_id?.startsWith("gw") ? "gateway" : "satellite",
    node_id: "sat1",
    port: "user",
    direction: overrides.port === "optical" ? "rx" : "tx",
    resource: "power",
    capacity: 200,
    used_mean: 0,
    used_peak: 0,
    used_p95: 0,
    utilisation_mean: 0,
    utilisation_peak: 0,
    utilisation_p95: 0,
    over_capacity_fraction: 0,
    ...overrides,
  };
}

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

/** KPI record with plausible values; ``overrides`` set the fields a test cares about. */
export function kpiRecord(overrides: Partial<KpiRecord> = {}): KpiRecord {
  return {
    available_fraction: 1,
    demand_met_fraction: 0.5,
    throughput_mean_bps: 150e6,
    throughput_percentiles_bps: { p5: 100e6, p50: 150e6, p95: 200e6 },
    goodput_mean_bps: 149e6,
    delay_mean_s: 0.012,
    delay_percentiles_s: { p5: 0.01, p50: 0.012, p95: 0.02 },
    jitter_s: 0.002,
    delay_change_mean_s: 0.0001,
    capacity_mean_bps: 300e6,
    spectral_efficiency_bps_per_hz: 2.5,
    sinr_percentiles_db: { p5: 8, p50: 12, p95: 15 },
    margin_percentiles_db: { p5: 1, p50: 3, p95: 5 },
    modcod_fraction: [0, 0.25, 0.75],
    outage_count: 0,
    outage_mean_s: 0,
    outage_max_s: 0,
    mtbo_s: null,
    path_switches: 1,
    backup_fraction: 0.1,
    delivered_bits: 4.5e9,
    unmet_bits: 0,
    demand_satisfaction: 1,
    loss_rate: 0.001,
    utilisation_mean: 0.4,
    utilisation_peak: 0.8,
    fairness_jain: 0.99,
    ...overrides,
  };
}

export function terminalSeries(overrides: Partial<TerminalStepSeries> & { terminal_id: string }): TerminalStepSeries {
  return {
    scheduled: [true, true, false],
    available: [true, false, false],
    reason: ["OK", "LOW_SINR", "NOT_SCHEDULED"],
    serving_path: [0, -1, -1],
    modcod_index: [2, -1, -1],
    demand_bps: [100e6, 100e6, 0],
    throughput_bps: [100e6, 0, null],
    goodput_bps: [99e6, 0, null],
    sinr_db: [12, -1, null],
    margin_db: [3, -2, null],
    delay_s: [0.012, null, null],
    ...overrides,
  };
}

/** ``/run`` result over the ``PLAN_VIEW`` steps: carriers c1 (ut1, ut2) and c2 (ut2), and three interfaces. */
export const RUN_RESULT: RunResult = {
  kpis: {
    percentiles: [5, 50, 95],
    run: kpiRecord({ modcod_fraction: null }),
    carriers: [
      { ...kpiRecord(), carrier_id: "c1" },
      { ...kpiRecord({ available_fraction: 0.5, modcod_fraction: [1, 0, 0] }), carrier_id: "c2" },
    ],
    terminals: [
      { ...kpiRecord(), carrier_id: "c1", terminal_id: "ut1" },
      { ...kpiRecord({ throughput_mean_bps: null }), carrier_id: "c1", terminal_id: "ut2" },
      { ...kpiRecord(), carrier_id: "c2", terminal_id: "ut2" },
    ],
    assets: {
      interfaces: [
        assetRecord({ node_id: "sat1", port: "user", resource: "power", capacity: 200, used_peak: 160, utilisation_mean: 0.5, utilisation_peak: 0.8 }),
        assetRecord({ node_id: "gw1", port: "feeder", resource: "bandwidth", capacity: null, used_peak: 250e6, utilisation_mean: null, utilisation_peak: null }),
        assetRecord({ node_id: "gw1", port: "feeder", resource: "power", capacity: 500, used_peak: 400, utilisation_mean: 0.6, utilisation_peak: 1.2 }),
        assetRecord({ node_id: "sat1", port: "optical", resource: "throughput", capacity: 1e10, used_peak: 0, utilisation_mean: 0, utilisation_peak: 0 }),
      ],
      nodes: [],
      fleet: [],
    },
    validation: VALID_REPORT,
  },
  series: {
    offsets_s: [0, 10, 20],
    carriers: [
      {
        carrier_id: "c1",
        entry_index: [0, 0, -1],
        throughput_bps: [200e6, 100e6, null],
        goodput_bps: [198e6, 99e6, null],
        terminals: [
          terminalSeries({ terminal_id: "ut1" }),
          terminalSeries({ terminal_id: "ut2", reason: ["OK", "OK", "NOT_SCHEDULED"], serving_path: [0, 1, -1], available: [true, true, false] }),
        ],
      },
      {
        carrier_id: "c2",
        entry_index: [-1, 1, 1],
        throughput_bps: [null, 50e6, 50e6],
        goodput_bps: [null, 50e6, 50e6],
        terminals: [terminalSeries({ terminal_id: "ut2", scheduled: [false, true, true] })],
      },
    ],
    assets: [
      { node_kind: "satellite", node_id: "sat1", port: "user", direction: "tx", resource: "power", capacity: 200, used: [160, 80, null] },
      { node_kind: "gateway", node_id: "gw1", port: "feeder", direction: "tx", resource: "bandwidth", capacity: null, used: [250e6, 0, 0] },
      { node_kind: "gateway", node_id: "gw1", port: "feeder", direction: "tx", resource: "power", capacity: 500, used: [400, 600, 100] },
      { node_kind: "satellite", node_id: "sat1", port: "optical", direction: "rx", resource: "throughput", capacity: 1e10, used: [0, 0, 0] },
    ],
  },
};

export function fakeClient(overrides: Partial<ApiClient> = {}): ApiClient {
  return {
    health: () => Promise.resolve({ status: "ok", version: "test" }),
    validate: () => Promise.resolve(VALID_REPORT),
    planView: () => Promise.resolve(PLAN_VIEW),
    run: () => Promise.resolve(RUN_RESULT),
    ...overrides,
  };
}
