import type { Metric } from "../api/types";

const DASH = "—";

function fixed(value: Metric, render: (value: number) => string): string {
  return value === null || !Number.isFinite(value) ? DASH : render(value);
}

/** Bit rate with an SI prefix, for example ``1.27 Gbps``. */
export function formatBps(value: Metric): string {
  return fixed(value, (bps) => {
    const magnitude = Math.abs(bps);
    if (magnitude >= 1e9) return `${(bps / 1e9).toFixed(2)} Gbps`;
    if (magnitude >= 1e6) return `${(bps / 1e6).toFixed(1)} Mbps`;
    if (magnitude >= 1e3) return `${(bps / 1e3).toFixed(1)} kbps`;
    return `${bps.toFixed(0)} bps`;
  });
}

/** Volume in bits with an SI prefix, for example ``4.50 Gbit``. */
export function formatBits(value: Metric): string {
  return fixed(value, (bits) => formatBps(bits).replace("bps", "bit"));
}

/** Fraction in [0, 1] as a percentage. */
export function formatPercent(value: Metric, digits = 1): string {
  return fixed(value, (fraction) => `${(fraction * 100).toFixed(digits)} %`);
}

/** Seconds shown in milliseconds. */
export function formatMs(value: Metric, digits = 1): string {
  return fixed(value, (seconds) => `${(seconds * 1e3).toFixed(digits)} ms`);
}

/** Duration in seconds. */
export function formatSeconds(value: Metric): string {
  return fixed(value, (seconds) => `${seconds.toFixed(0)} s`);
}

export function formatDb(value: Metric): string {
  return fixed(value, (db) => `${db.toFixed(1)} dB`);
}

export function formatNumber(value: Metric, digits = 2): string {
  return fixed(value, (number) => number.toFixed(digits));
}
