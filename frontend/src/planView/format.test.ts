import { describe, expect, it } from "vitest";

import { scaled, stepTimeUtc } from "./format";

describe("stepTimeUtc", () => {
  it("adds the offset to the epoch", () => {
    expect(stepTimeUtc("2026-01-01T00:00:00Z", 150)).toBe("2026-01-01 00:02:30");
  });

  it("is empty for an epoch that is not a date", () => {
    expect(stepTimeUtc("", 0)).toBe("");
  });
});

describe("scaled", () => {
  it("scales to the unit with the given digits", () => {
    expect(scaled(19.7e9, { factor: 1e9, unit: "GHz", digits: 3 })).toBe("19.700 GHz");
    expect(scaled(250e6, { factor: 1e6, unit: "MHz" })).toBe("250.0 MHz");
  });

  it("shows an undefined value as an em dash", () => {
    expect(scaled(null, { factor: 1, unit: "dB" })).toBe("—");
  });
});
