import { render } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { PlotlyChart } from "./PlotlyChart";

describe("PlotlyChart", () => {
  it("draws with Plotly.react and redraws in place on new data", () => {
    const layout = { title: { text: "t" } };
    const { getByRole, rerender } = render(<PlotlyChart data={[{ type: "scattergeo" }]} layout={layout} label="Chart" />);
    const element = getByRole("img", { name: "Chart" });
    expect(Plotly.react).toHaveBeenCalledWith(element, [{ type: "scattergeo" }], layout, { responsive: true, displaylogo: false });
    rerender(<PlotlyChart data={[{ type: "scatter" }]} layout={layout} config={{ staticPlot: true }} label="Chart" />);
    expect(vi.mocked(Plotly.react).mock.calls[1]).toEqual([element, [{ type: "scatter" }], layout, { staticPlot: true }]);
  });

  it("sets the container height when given", () => {
    const { getByRole } = render(<PlotlyChart data={[]} layout={{}} label="Chart" height={240} />);
    expect(getByRole("img").style.height).toBe("240px");
  });

  it("purges the plot on unmount", () => {
    const { getByRole, unmount } = render(<PlotlyChart data={[]} layout={{}} label="Chart" />);
    const element = getByRole("img");
    unmount();
    expect(Plotly.purge).toHaveBeenCalledWith(element);
  });
});
