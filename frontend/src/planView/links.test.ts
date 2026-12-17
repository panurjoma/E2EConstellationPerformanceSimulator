import { describe, expect, it } from "vitest";

import { ISL_VIEW } from "../test/fixtures";
import { interfaceLabel, linkRows, spectrumLabel } from "./links";

describe("interfaceLabel", () => {
  it("shows the port with its antenna type, or a dash when unknown", () => {
    expect(interfaceLabel({ port: "feeder", technology: "rf", antenna_type: "parabolic" })).toBe("feeder (parabolic)");
    expect(interfaceLabel({ port: "optical", technology: "optical" })).toBe("optical");
    expect(interfaceLabel(null)).toBe("—");
  });
});

describe("spectrumLabel", () => {
  it("shows the RF band or the optical wavelength and rate", () => {
    expect(spectrumLabel({ port: "feeder", technology: "rf", band: "Ka" })).toBe("Ka");
    expect(spectrumLabel({ port: "feeder", technology: "rf" })).toBe("RF");
    expect(spectrumLabel({ port: "optical", technology: "optical", wavelength_nm: 1550, data_rate_bps: 1e10 })).toBe("1550 nm, 10 Gbps");
    expect(spectrumLabel({ port: "optical", technology: "optical", wavelength_nm: 1550 })).toBe("1550 nm");
    expect(spectrumLabel({ port: "optical", technology: "optical" })).toBe("optical");
    expect(spectrumLabel(undefined)).toBe("—");
  });
});

describe("linkRows", () => {
  it("lists the hops of a carrier with link class, technology and interfaces", () => {
    const rows = linkRows(ISL_VIEW, { carrierId: "c3" });
    expect(rows.map((row) => [row.hop, row.linkClass, row.technology, row.spectrum])).toEqual([
      ["gw1 → sat1", "—", "RF", "—"],
      ["sat1 → sat2", "ISL", "Optical", "1550 nm, 10 Gbps"],
      ["sat2 → ut1", "—", "RF", "—"],
    ]);
    expect(rows[1]).toMatchObject({ entryIndex: 2, carrierId: "c3", terminalId: "ut1", beamId: "b3", txInterface: "optical" });
  });

  it("lists every carrier without a selection and shows hop errors as the link class", () => {
    const rows = linkRows(ISL_VIEW, { carrierId: null });
    expect(new Set(rows.map((row) => row.carrierId))).toEqual(new Set(["c1", "c2", "c3"]));
    expect(rows[0]).toMatchObject({ linkClass: "feeder_uplink", spectrum: "Ka", txInterface: "feeder (parabolic)", rxInterface: "feeder" });
    expect(rows[1]?.linkClass).toBe("sat1 has no user port");
    expect(rows[2]).toMatchObject({ terminalId: "ut2", hop: "gw1 → sat1" });
  });
});
