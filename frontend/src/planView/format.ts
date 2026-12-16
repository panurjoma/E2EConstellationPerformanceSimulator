/** UTC time of an offset from the epoch, as ``YYYY-MM-DD HH:MM:SS``; empty when the epoch is not a date. */
export function stepTimeUtc(epochUtc: string, offsetS: number): string {
  const epoch = Date.parse(epochUtc);
  if (Number.isNaN(epoch)) {
    return "";
  }
  return new Date(epoch + offsetS * 1000).toISOString().slice(0, 19).replace("T", " ");
}

/** Value scaled to a unit, such as GHz from Hz; an em dash when undefined. */
export function scaled(value: number | null, { factor, unit, digits = 1 }: { factor: number; unit: string; digits?: number }): string {
  return value === null ? "—" : `${(value / factor).toFixed(digits)} ${unit}`;
}
