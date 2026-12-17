import { describe, expect, it } from "vitest";

import { SERIES_COLORS, seriesColor } from "./palette";

describe("seriesColor", () => {
  it("cycles through the palette", () => {
    expect(seriesColor(0)).toBe(SERIES_COLORS[0]);
    expect(seriesColor(SERIES_COLORS.length + 1)).toBe(SERIES_COLORS[1]);
  });
});
