import { describe, expect, it } from "vitest";

import { offsetSeconds, utcAt } from "./time";

describe("time offsets", () => {
  it("gives the seconds between two UTC times", () => {
    expect(offsetSeconds("2026-01-01T00:00:00Z", "2026-01-01T00:01:40Z")).toBe(100);
    expect(offsetSeconds("bad", "2026-01-01T00:00:00Z")).toBeNull();
  });

  it("gives the UTC time at an offset, without zero milliseconds", () => {
    expect(utcAt("2026-01-01T00:00:00Z", 40)).toBe("2026-01-01T00:00:40Z");
    expect(utcAt("2026-01-01T00:00:00Z", 0.5)).toBe("2026-01-01T00:00:00.500Z");
    expect(utcAt("bad", 1)).toBeNull();
    expect(utcAt("2026-01-01T00:00:00Z", Number.NaN)).toBeNull();
  });
});
