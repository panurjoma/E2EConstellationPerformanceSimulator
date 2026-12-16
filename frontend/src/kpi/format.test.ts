import { describe, expect, it } from "vitest";

import { formatBits, formatBps, formatDb, formatMs, formatNumber, formatPercent, formatSeconds } from "./format";

describe("KPI formatting", () => {
  it("picks the bit-rate prefix from the magnitude", () => {
    expect(formatBps(1.27e9)).toBe("1.27 Gbps");
    expect(formatBps(150e6)).toBe("150.0 Mbps");
    expect(formatBps(2500)).toBe("2.5 kbps");
    expect(formatBps(12)).toBe("12 bps");
    expect(formatBits(4.5e9)).toBe("4.50 Gbit");
  });

  it("formats fractions, delays, durations, decibels and plain numbers", () => {
    expect(formatPercent(0.5)).toBe("50.0 %");
    expect(formatMs(0.0123)).toBe("12.3 ms");
    expect(formatSeconds(30)).toBe("30 s");
    expect(formatDb(-1.25)).toBe("-1.3 dB");
    expect(formatNumber(0.987)).toBe("0.99");
  });

  it("shows a dash for undefined or non-finite values", () => {
    expect(formatBps(null)).toBe("—");
    expect(formatPercent(Number.NaN)).toBe("—");
  });
});
