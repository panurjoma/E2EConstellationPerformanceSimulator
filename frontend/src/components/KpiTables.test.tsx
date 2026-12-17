import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RUN_RESULT } from "../test/fixtures";
import { KpiTables } from "./KpiTables";

describe("KpiTables", () => {
  it("lists carriers and terminals, highlights every selected scope and reports a clicked row", () => {
    const onSelect = vi.fn();
    const selected = [
      { kind: "carrier", carrierId: "c2" },
      { kind: "terminal", carrierId: "c1", terminalId: "ut1" },
    ] as const;
    render(<KpiTables report={RUN_RESULT.kpis} selected={[...selected]} onSelect={onSelect} />);
    const carriers = screen.getByRole("table", { name: "Carrier KPIs" });
    expect(within(carriers).getAllByRole("row")).toHaveLength(3);
    expect(within(carriers).getByText("c2").closest("tr")?.className).toBe("active");
    expect(within(carriers).getByText("c1").closest("tr")?.className).toBe("");
    expect(within(screen.getByRole("table", { name: "Terminal KPIs" })).getByText("ut1").closest("tr")?.className).toBe("active");
    expect(within(carriers).getAllByText("50.0 %")).toHaveLength(3);
    const terminals = screen.getByRole("table", { name: "Terminal KPIs" });
    fireEvent.click(within(terminals).getAllByText("ut2")[0]!);
    expect(onSelect).toHaveBeenCalledWith({ kind: "terminal", carrierId: "c1", terminalId: "ut2" });
    expect(within(terminals).getAllByText("—")).toHaveLength(1);
  });
});
