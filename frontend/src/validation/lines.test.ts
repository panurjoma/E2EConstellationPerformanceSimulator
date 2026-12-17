import { describe, expect, it } from "vitest";

import type { Tier } from "../api/types";
import { VALID_REPORT, violation } from "../test/fixtures";
import { validationLines, violationLine } from "./lines";

describe("violationLine", () => {
  it("formats the tier, rule, element and message", () => {
    expect(violationLine(violation({ tier: 1, rule: "min_elevation", element: "gw1->sat1" }))).toBe(
      "[geometry] min_elevation · gw1->sat1: node x is not in the scenario",
    );
  });

  it("shows an unknown tier as its number", () => {
    expect(violationLine(violation({ tier: 7 as Tier }))).toMatch(/^\[7\] /);
  });
});

describe("validationLines", () => {
  it("splits rejections (tiers 0 and 1) from flags (tier 2)", () => {
    const report = { ...VALID_REPORT, violations: [violation({}), violation({ tier: 1 }), ...VALID_REPORT.violations] };
    const { rejections, flags } = validationLines(report);
    expect(rejections).toEqual([
      "[references] unknown_node · entry 0: node x is not in the scenario",
      "[geometry] unknown_node · entry 0: node x is not in the scenario",
    ]);
    expect(flags).toEqual(["[budget] power_budget · sat1 user: over budget"]);
  });
});
