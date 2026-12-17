import { describe, expect, it } from "vitest";

import { CARRIER_FIELDS, type FieldSpec, fromDisplay, toDisplay } from "./fields";

const GHZ: FieldSpec = { key: "f", label: "f", type: "number", scale: 1e9 };

describe("field conversion", () => {
  it("shows stored values in display units without float noise", () => {
    expect(toDisplay(19.5e9, 1e9)).toBe("19.5");
    expect(toDisplay(0.0005, 1e-3)).toBe("0.5");
    expect(toDisplay("Ka")).toBe("Ka");
    expect(toDisplay(undefined)).toBe("");
    expect(toDisplay(Number.NaN)).toBe("");
  });

  it("stores typed numbers in SI units", () => {
    expect(fromDisplay(GHZ, "19.5")).toBe(19.5e9);
    expect(fromDisplay(GHZ, "abc")).toBeNull();
    expect(fromDisplay(GHZ, " ")).toBeNull();
    expect(fromDisplay({ ...GHZ, optional: true }, "")).toBeUndefined();
    expect(fromDisplay({ key: "b", label: "b", type: "text" }, "Ku")).toBe("Ku");
  });

  it("round-trips every carrier field", () => {
    for (const spec of CARRIER_FIELDS.filter((field) => field.type === "number")) {
      expect(fromDisplay(spec, toDisplay(1234.5, spec.scale))).toBe(1234.5);
    }
  });
});
