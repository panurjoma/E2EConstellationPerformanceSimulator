import { describe, expect, it } from "vitest";

import { RUN_RESULT } from "../test/fixtures";
import {
  keptScopes,
  RUN_SCOPE,
  scopeCarrier,
  scopeKey,
  scopeLabel,
  scopeOptions,
  scopeRates,
  scopeRecord,
  scopeTerminals,
  selectionTerminals,
  sumSeries,
  toggleScope,
} from "./scope";

const { kpis, series } = RUN_RESULT;
const C1 = { kind: "carrier", carrierId: "c1" } as const;
const UT2_C1 = { kind: "terminal", carrierId: "c1", terminalId: "ut2" } as const;

describe("scope keys and labels", () => {
  it("names each kind of scope", () => {
    expect([RUN_SCOPE, C1, UT2_C1].map(scopeKey)).toEqual(["run", "carrier:c1", "terminal:c1:ut2"]);
    expect([RUN_SCOPE, C1, UT2_C1].map(scopeLabel)).toEqual(["Whole run", "Carrier c1", "Terminal ut2 on c1"]);
  });
});

describe("scopeOptions", () => {
  it("lists the run, then each carrier followed by its terminals", () => {
    expect(scopeOptions(kpis).map((option) => option.key)).toEqual(["run", "carrier:c1", "terminal:c1:ut1", "terminal:c1:ut2", "carrier:c2", "terminal:c2:ut2"]);
  });
});

describe("scopeRecord", () => {
  it("finds the record of the scope", () => {
    expect(scopeRecord(kpis, RUN_SCOPE)).toBe(kpis.run);
    expect(scopeRecord(kpis, { kind: "carrier", carrierId: "c2" })).toBe(kpis.carriers[1]);
    expect(scopeRecord(kpis, UT2_C1)).toBe(kpis.terminals[1]);
    expect(scopeRecord(kpis, { kind: "carrier", carrierId: "nope" })).toBeNull();
  });
});

describe("scopeTerminals", () => {
  it("keeps the terminals of the scope with their carrier", () => {
    const ids = (scope: Parameters<typeof scopeTerminals>[1]) => scopeTerminals(series, scope).map((item) => `${item.carrierId}/${item.series.terminal_id}`);
    expect(ids(RUN_SCOPE)).toEqual(["c1/ut1", "c1/ut2", "c2/ut2"]);
    expect(ids(C1)).toEqual(["c1/ut1", "c1/ut2"]);
    expect(ids(UT2_C1)).toEqual(["c1/ut2"]);
  });
});

describe("sumSeries", () => {
  it("adds element-wise and keeps null where every input is null", () => {
    expect(sumSeries([[1, null, null], [2, 3, null]], 3)).toEqual([3, 3, null]);
    expect(sumSeries([], 2)).toEqual([null, null]);
  });
});

describe("scopeRates", () => {
  it("sums the carrier rates over the run and the scheduled demand of its terminals", () => {
    expect(scopeRates(series, RUN_SCOPE)).toEqual({
      throughput: [200e6, 150e6, 50e6],
      goodput: [198e6, 149e6, 50e6],
      demand: [200e6, 300e6, 0],
    });
  });

  it("uses the carrier series for a carrier and the terminal series for a terminal", () => {
    expect(scopeRates(series, C1).throughput).toEqual([200e6, 100e6, null]);
    expect(scopeRates(series, UT2_C1)).toEqual({ throughput: [100e6, 0, null], goodput: [99e6, 0, null], demand: [100e6, 100e6, null] });
  });

  it("is empty for a terminal that is not in the series", () => {
    expect(scopeRates(series, { kind: "terminal", carrierId: "c1", terminalId: "x" })).toEqual({ throughput: [], goodput: [], demand: [null, null, null] });
  });
});

describe("scopeCarrier", () => {
  it("is the carrier of the scope, none for the run", () => {
    expect(scopeCarrier(RUN_SCOPE)).toBeNull();
    expect(scopeCarrier(UT2_C1)).toBe("c1");
  });
});

describe("keptScopes", () => {
  it("keeps the scopes still in the options and falls back to the whole run", () => {
    const options = scopeOptions(kpis);
    expect(keptScopes([C1, { kind: "carrier", carrierId: "gone" }], options)).toEqual([C1]);
    expect(keptScopes([{ kind: "carrier", carrierId: "gone" }], options)).toEqual([RUN_SCOPE]);
  });
});

describe("toggleScope", () => {
  it("replaces the default whole run, then adds and removes scopes", () => {
    expect(toggleScope([RUN_SCOPE], C1)).toEqual([C1]);
    expect(toggleScope([C1], UT2_C1)).toEqual([C1, UT2_C1]);
    expect(toggleScope([C1, UT2_C1], C1)).toEqual([UT2_C1]);
    expect(toggleScope([C1], RUN_SCOPE)).toEqual([C1, RUN_SCOPE]);
  });

  it("falls back to the whole run when the last scope is removed", () => {
    expect(toggleScope([C1], C1)).toEqual([RUN_SCOPE]);
    expect(toggleScope([RUN_SCOPE], RUN_SCOPE)).toEqual([RUN_SCOPE]);
  });
});

describe("selectionTerminals", () => {
  it("lists the terminals of every scope once, in selection order", () => {
    const ids = selectionTerminals(series, [UT2_C1, C1, { kind: "carrier", carrierId: "c2" }]).map((item) => `${item.carrierId}/${item.series.terminal_id}`);
    expect(ids).toEqual(["c1/ut2", "c1/ut1", "c2/ut2"]);
  });
});
