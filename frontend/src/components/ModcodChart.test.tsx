import { render, screen } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ModcodChart } from "./ModcodChart";

const SCENARIO = { carriers: [{ id: "c1", modcod_table_id: "t" }], modcod_tables: [{ id: "t", bits_per_symbol: [1, 2] }] };

describe("ModcodChart", () => {
  it("labels the bars by index without a scenario", () => {
    render(<ModcodChart scopes={[{ name: "Carrier c1", fractions: [0.4, 0.6], carrierId: "c1" }]} scenario={null} />);
    expect(vi.mocked(Plotly.react).mock.calls[0]?.[1]).toMatchObject([{ x: ["MODCOD 0", "MODCOD 1"], y: [40, 60] }]);
  });

  it("groups the bars of several scopes, labelled from the scenario", () => {
    const scopes = [
      { name: "Carrier c1", fractions: [0.4, 0.6], carrierId: "c1" },
      { name: "Whole run", fractions: null, carrierId: null },
      { name: "Terminal ut1 on c1", fractions: [1, 0], carrierId: "c1" },
    ];
    render(<ModcodChart scopes={scopes} scenario={SCENARIO} />);
    const data = vi.mocked(Plotly.react).mock.calls.at(-1)?.[1] as { name: string; x: string[] }[];
    expect(data.map((trace) => trace.name)).toEqual(["Carrier c1", "Terminal ut1 on c1"]);
    expect(data[1]?.x).toEqual(["0: 1 b/sym", "1: 2 b/sym"]);
  });

  it("asks for a carrier when there are no fractions", () => {
    render(<ModcodChart scopes={[{ name: "Whole run", fractions: null, carrierId: null }]} scenario={null} />);
    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.getByText("Select a carrier or terminal to see its MODCOD distribution.")).toBeTruthy();
  });
});
