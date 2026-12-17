import { render, screen } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ModcodChart } from "./ModcodChart";

describe("ModcodChart", () => {
  it("labels the bars by index without a scenario", () => {
    render(<ModcodChart fractions={[0.4, 0.6]} scenario={null} carrierId="c1" />);
    expect(vi.mocked(Plotly.react).mock.calls[0]?.[1]).toMatchObject([{ x: ["MODCOD 0", "MODCOD 1"], y: [40, 60] }]);
  });

  it("asks for a carrier when there are no fractions", () => {
    render(<ModcodChart fractions={null} scenario={null} carrierId={null} />);
    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.getByText("Select a carrier or terminal to see its MODCOD distribution.")).toBeTruthy();
  });
});
