import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { CarrierConfig, EntrySummary } from "../study/carriers";
import { CarrierPanel } from "./CarrierPanel";

const CONFIG: CarrierConfig = { id: "c1", centerFrequencyHz: 19.7e9, bandwidthHz: 250e6, rolloff: 0.2, modcodTableId: "dvbs2x", implementationLossDb: 1 };
const ENTRY: EntrySummary = {
  entryIndex: 0,
  carrierId: "c1",
  startUtc: "2026-01-01T00:00:00Z",
  endUtc: "2026-01-01T00:02:30Z",
  interferenceMode: "delta_only",
  beamIds: ["b1"],
  terminals: [
    { terminalId: "ut1", share: 0.6, demandBps: 3e8 },
    { terminalId: "ut2", share: null, demandBps: null },
  ],
};

function renderPanel(props: Partial<Parameters<typeof CarrierPanel>[0]> = {}) {
  const onSelect = vi.fn();
  render(
    <CarrierPanel
      carriers={["c1", "c2"]}
      selected="c1"
      onSelect={onSelect}
      config={CONFIG}
      entries={[ENTRY]} activeEntryIndices={new Set([0])}
      links={[]}
      planes={[]}
      {...props}
    />,
  );
  return onSelect;
}

describe("CarrierPanel", () => {
  it("shows the carrier configuration and its entries, marking the active one", () => {
    renderPanel();
    expect(screen.getByText("19.700 GHz")).toBeTruthy();
    expect(screen.getByText("250.0 MHz")).toBeTruthy();
    expect(screen.getByText("dvbs2x")).toBeTruthy();
    expect(screen.getByText("ut1 (0.6, 300 Mbps), ut2 (—, —)")).toBeTruthy();
    expect(screen.getByText("delta_only").closest("tr")?.className).toBe("active");
  });

  it("shows dashes for missing configuration values and leaves inactive entries unmarked", () => {
    renderPanel({ config: { ...CONFIG, rolloff: null, modcodTableId: null }, activeEntryIndices: new Set() });
    expect(screen.getAllByText("—")).toHaveLength(2);
    expect(screen.getByText("delta_only").closest("tr")?.className).toBe("");
  });

  it("selects a carrier or all carriers", () => {
    const onSelect = renderPanel();
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "c2" } });
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "__all__" } });
    expect(onSelect.mock.calls).toEqual([["c2"], [null]]);
  });

  it("shows no table when all carriers are selected", () => {
    renderPanel({ selected: null, config: null });
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("switches between the carrier, links and constellation tabs", () => {
    renderPanel();
    expect(screen.getByRole("tab", { name: "Carrier" }).getAttribute("aria-selected")).toBe("true");
    fireEvent.click(screen.getByRole("tab", { name: "Links" }));
    expect(screen.getByRole("tab", { name: "Links" }).className).toBe("active");
    expect(screen.getByText("No paths scheduled. Show the plan view to list the links.")).toBeTruthy();
    expect(screen.queryByText("delta_only")).toBeNull();
    fireEvent.click(screen.getByRole("tab", { name: "Constellation" }));
    expect(screen.getByText("The scenario has no satellites.")).toBeTruthy();
  });

  it("notes a carrier missing from the scenario", () => {
    renderPanel({ selected: "c9", config: null, entries: [] });
    expect(screen.getByText("Carrier c9 is not in the scenario catalogue.")).toBeTruthy();
  });
});
