/** Seconds from ``epochUtc`` to ``utc``; ``null`` when either is not a date. */
export function offsetSeconds(epochUtc: string, utc: string): number | null {
  const start = Date.parse(epochUtc);
  const moment = Date.parse(utc);
  return Number.isFinite(start) && Number.isFinite(moment) ? (moment - start) / 1000 : null;
}

/** ISO UTC time ``seconds`` after ``epochUtc``, without milliseconds when they are zero (``null`` on a bad epoch). */
export function utcAt(epochUtc: string, seconds: number): string | null {
  const start = Date.parse(epochUtc);
  if (!Number.isFinite(start) || !Number.isFinite(seconds)) {
    return null;
  }
  return new Date(start + seconds * 1000).toISOString().replace(".000Z", "Z");
}
