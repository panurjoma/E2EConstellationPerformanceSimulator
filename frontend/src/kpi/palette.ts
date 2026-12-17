/** Colours of overlaid series (scopes, interfaces), in selection order. */
export const SERIES_COLORS = ["#669bbc", "#f3a712", "#2ca58d", "#b8b8ff", "#a8c686", "#8e44ad", "#17becf", "#e4572e"];

export function seriesColor(index: number): string {
  return SERIES_COLORS[index % SERIES_COLORS.length] as string;
}
