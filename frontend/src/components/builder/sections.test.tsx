import { fireEvent, render, screen, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { type ComponentType, useState } from "react";
import { describe, expect, it, vi } from "vitest";

import type { JsonObject, StudyRequest } from "../../api/types";
import type { SectionProps } from "../../builder/draft";
import { entries, routePath } from "../../builder/entries";
import { nodeIds, nodes } from "../../builder/nodes";
import { EXAMPLES_DIR } from "../../test/fixtures";
import { AssetsSection } from "./AssetsSection";
import { CarriersSection } from "./CarriersSection";
import { ConstellationSection } from "./ConstellationSection";
import { EntriesSection } from "./EntriesSection";
import { CommitInput, FieldGrid } from "./FieldGrid";
import { RawJsonSection } from "./RawJsonSection";

function example(): StudyRequest {
  const read = (part: string) => JSON.parse(readFileSync(resolve(EXAMPLES_DIR, "constellation", `${part}.json`), "utf8")) as JsonObject;
  return { scenario: read("scenario"), plan: read("plan"), time_base: read("time_base") };
}

/** Renders ``Component`` over a stateful draft; ``latest()`` gives the draft after the edits. */
function renderSection(Component: ComponentType<SectionProps>, initial: StudyRequest = example()) {
  let current = initial;
  function Harness() {
    const [draft, setDraft] = useState(initial);
    return (
      <Component
        draft={draft}
        onChange={(next) => {
          current = next;
          setDraft(next);
        }}
      />
    );
  }
  render(<Harness />);
  return { latest: () => current };
}

const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const choose = type;
const node = (study: StudyRequest, id: string) => nodes(study.scenario).find((item) => item.id === id)!;
const firstEntry = (study: StudyRequest) => entries(study.plan)[0]!;

describe("FieldGrid", () => {
  it("keeps partial numbers, commits parsed ones in SI units and shows outside changes", () => {
    const onChange = vi.fn();
    const spec = { key: "f", label: "Freq", type: "number" as const, scale: 1e9 };
    const { rerender } = render(<FieldGrid label="Carrier" fields={[spec]} value={{ f: 19.5e9 }} onChange={onChange} />);
    const input = screen.getByLabelText("Carrier Freq") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "-" } });
    expect(input.value).toBe("-");
    expect(onChange).not.toHaveBeenCalled();
    fireEvent.change(input, { target: { value: "20" } });
    expect(onChange).toHaveBeenCalledWith("f", 20e9);
    rerender(<FieldGrid label="Carrier" fields={[spec]} value={{ f: 21e9 }} onChange={onChange} />);
    expect(input.value).toBe("21");
  });

  it("offers select options, keeping an unknown stored value", () => {
    const onChange = vi.fn();
    const spec = { key: "t", label: "Table", type: "select" as const };
    render(<FieldGrid label="C" fields={[spec]} value={{ t: "old" }} options={{ t: ["dvbs2x"] }} onChange={onChange} />);
    const select = screen.getByLabelText("C Table") as HTMLSelectElement;
    expect([...select.options].map((option) => option.value)).toEqual(["old", "dvbs2x"]);
    fireEvent.change(select, { target: { value: "dvbs2x" } });
    expect(onChange).toHaveBeenCalledWith("t", "dvbs2x");
  });

  it("shows an empty select without a value or options", () => {
    render(<FieldGrid label="C" fields={[{ key: "t", label: "Table", type: "select" }]} value={{}} onChange={vi.fn()} />);
    expect((screen.getByLabelText("C Table") as HTMLSelectElement).options).toHaveLength(0);
  });

  it("commits an id on Enter or blur only when changed", () => {
    const onCommit = vi.fn();
    render(<CommitInput label="Id" value="c1" onCommit={onCommit} />);
    const input = screen.getByLabelText("Id") as HTMLInputElement;
    fireEvent.change(input, { target: { value: " k1 " } });
    fireEvent.keyDown(input, { key: "a" });
    expect(onCommit).not.toHaveBeenCalled();
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onCommit).toHaveBeenCalledWith("k1");
    expect(input.value).toBe("c1");
    fireEvent.blur(input);
    expect(onCommit).toHaveBeenCalledOnce();
  });
});

describe("CarriersSection", () => {
  it("edits the time base and a carrier in display units", () => {
    const { latest } = renderSection(CarriersSection);
    type("Time base Step (s)", "5");
    type("Carrier c1 Bandwidth (MHz)", "100");
    choose("Carrier c1 MODCOD table", "dvbs2x");
    expect(latest().time_base.step_s).toBe(5);
    expect((latest().scenario.carriers as JsonObject[])[0]).toMatchObject({ bandwidth_hz: 100e6, modcod_table_id: "dvbs2x" });
  });

  it("adds, renames and removes carriers, renaming plan references", () => {
    const { latest } = renderSection(CarriersSection);
    fireEvent.click(screen.getByRole("button", { name: "Add carrier" }));
    expect((latest().scenario.carriers as JsonObject[]).map((carrier) => carrier.id)).toEqual(["c1", "c2", "c3", "c4", "c5"]);
    type("Carrier c1 id", "k1");
    fireEvent.blur(screen.getByLabelText("Carrier c1 id"));
    expect(firstEntry(latest()).carrier_id).toBe("k1");
    fireEvent.click(screen.getByRole("button", { name: "Remove carrier c5" }));
    expect(latest().scenario.carriers).toHaveLength(4);
  });
});

describe("EntriesSection", () => {
  it("edits the carrier, interval as offsets, share and demand", () => {
    const { latest } = renderSection(EntriesSection);
    choose("Entry carrier", "c2");
    type("Entry start (s)", "10");
    type("Entry end (s)", "50");
    type("ut_casablanca share", "0.5");
    type("ut_casablanca demand (Mbps)", "150");
    expect(firstEntry(latest())).toMatchObject({
      carrier_id: "c2",
      start_utc: "2026-01-01T00:00:10Z",
      end_utc: "2026-01-01T00:00:50Z",
      terminals: [{ terminal_id: "ut_casablanca", share: 0.5, demand_bps: 150e6 }],
    });
    type("Entry start (s)", "");
    type("ut_casablanca share", "x");
    expect(firstEntry(latest()).start_utc).toBe("2026-01-01T00:00:10Z");
  });

  it("adds a terminal, swaps it, moves it to a new beam and removes it", () => {
    const { latest } = renderSection(EntriesSection);
    fireEvent.click(screen.getByRole("button", { name: "Add terminal" }));
    expect(firstEntry(latest()).terminals).toHaveLength(2);
    choose("ut_lisbon terminal", "ut_berlin");
    expect(routePath(firstEntry(latest()), "ut_berlin")?.nodes.at(-1)).toBe("ut_berlin");
    choose("ut_berlin beam", "__new_beam__");
    expect((firstEntry(latest()).beams as JsonObject[]).map((beam) => beam.beam_id)).toEqual(["b1", "b2"]);
    fireEvent.click(screen.getByRole("button", { name: "Remove ut_berlin" }));
    expect(firstEntry(latest()).beams).toHaveLength(1);
  });

  it("reroutes a path and sets hop power", () => {
    const { latest } = renderSection(EntriesSection);
    const path = () => routePath(firstEntry(latest()), "ut_casablanca")!;
    choose("ut_casablanca node 2", "sat22");
    expect(path().nodes).toEqual(["gw_madeira", "sat22", "ut_casablanca"]);
    fireEvent.click(screen.getByRole("button", { name: "Insert a node after ut_casablanca node 2" }));
    expect(path().nodes).toEqual(["gw_madeira", "sat22", "sat11", "ut_casablanca"]);
    type("ut_casablanca hop 3 power (W)", "1");
    expect(path().tx_power_w).toEqual([80, 30, 1]);
    type("ut_casablanca hop 3 power (W)", "");
    fireEvent.click(screen.getByRole("button", { name: "Remove ut_casablanca node 3" }));
    expect(path().nodes).toEqual(["gw_madeira", "sat22", "ut_casablanca"]);
    fireEvent.click(screen.getByRole("button", { name: "Remove ut_casablanca node 2" }));
    expect(screen.getByRole("button", { name: "Remove ut_casablanca node 1" })).toHaveProperty("disabled", true);
  });

  it("keeps unknown ids selectable", () => {
    const study = example();
    const plan = { entries: [{ ...firstEntry(study), terminals: [{ terminal_id: "ghost" }], beams: [{ beam_id: "b1", routes: [{ terminal_id: "ghost", path: { nodes: ["x", "ghost"], tx_power_w: [1] } }] }] }] };
    renderSection(EntriesSection, { ...study, plan });
    expect(screen.getByLabelText("ghost terminal")).toHaveProperty("value", "ghost");
    expect(screen.getByLabelText("ghost node 1")).toHaveProperty("value", "x");
  });

  it("adds and removes entries", () => {
    const { latest } = renderSection(EntriesSection);
    fireEvent.click(screen.getByRole("button", { name: "Add entry" }));
    expect(entries(latest().plan)).toHaveLength(8);
    expect(screen.getByLabelText("Entry start (s)")).toHaveProperty("value", "0");
    expect(screen.getByLabelText("Entry end (s)")).toHaveProperty("value", "600");
    for (let count = 8; count > 0; count -= 1) {
      fireEvent.click(screen.getByRole("button", { name: "Remove entry" }));
    }
    expect(entries(latest().plan)).toHaveLength(0);
    expect(screen.getByRole("button", { name: "Remove entry" })).toHaveProperty("disabled", true);
  });
});

describe("AssetsSection", () => {
  it("edits a gateway antenna and switches its subtype", () => {
    const { latest } = renderSection(AssetsSection);
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "gw_madeira");
    type("RF antenna Power budget (W)", "150");
    type("Position Latitude (°)", "33");
    expect(node(latest(), "gw_madeira")).toMatchObject({ rf_antenna: { power_budget_w: 150 }, position: { lat_deg: 33 } });
    choose("Gateway subtype", "optical_ground_station");
    expect(node(latest(), "gw_madeira").rf_antenna).toBeUndefined();
    expect(screen.getByLabelText("Optical terminal Wavelength (nm)")).toBeTruthy();
  });

  it("adds, renames, retypes and removes a terminal", () => {
    const { latest } = renderSection(AssetsSection);
    fireEvent.click(screen.getByRole("button", { name: "Add terminal" }));
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "ut1");
    choose("Terminal subtype", "maritime_mobile");
    type("Motion Speed (m/s)", "12");
    expect(node(latest(), "ut1").motion).toMatchObject({ speed_mps: 12 });
    type("Node id", "ut_ship");
    fireEvent.blur(screen.getByLabelText("Node id"));
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "ut_ship");
    type("Node id", "gw_rome");
    fireEvent.blur(screen.getByLabelText("Node id"));
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "ut_ship");
    fireEvent.click(screen.getByRole("button", { name: "Remove node" }));
    expect(nodeIds(latest().scenario)).not.toContain("ut_ship");
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "gw_madeira");
  });

  it("renames a node used by the plan", () => {
    const { latest } = renderSection(AssetsSection);
    type("Node id", "gw_funchal");
    fireEvent.keyDown(screen.getByLabelText("Node id"), { key: "Enter" });
    expect(routePath(firstEntry(latest()), "ut_casablanca")?.nodes[0]).toBe("gw_funchal");
  });

  it("adds gateways and edits satellite payloads and interfaces", () => {
    const { latest } = renderSection(AssetsSection);
    fireEvent.click(screen.getByRole("button", { name: "Add RF gateway" }));
    expect(screen.getByLabelText("Node id")).toHaveProperty("value", "gw1");
    fireEvent.click(screen.getByRole("button", { name: "Add optical station" }));
    expect(node(latest(), "ogs1").optical_terminal).toBeTruthy();
    fireEvent.change(screen.getByRole("combobox", { name: "Node" }), { target: { value: "sat11" } });
    choose("Satellite Payload", "regenerative");
    type("Optical terminal Terminals (count)", "2");
    fireEvent.click(screen.getByRole("checkbox", { name: "Feeder RF antenna" }));
    expect(node(latest(), "sat11").feeder_antenna).toBeUndefined();
    fireEvent.click(screen.getByRole("button", { name: "Copy payload to all satellites" }));
    expect(node(latest(), "sat46")).toMatchObject({ payload: "regenerative", optical_terminal: { count: 2 } });
    expect(node(latest(), "sat46").feeder_antenna).toBeUndefined();
  });

  it("shows nothing to edit without nodes", () => {
    renderSection(AssetsSection, { ...example(), scenario: { nodes: [] } });
    expect(screen.queryByLabelText("Node id")).toBeNull();
    expect(screen.getByRole("button", { name: "Remove node" })).toHaveProperty("disabled", true);
  });
});

describe("ConstellationSection", () => {
  it("infers the Walker pattern and regenerates every satellite", () => {
    const { latest } = renderSection(ConstellationSection);
    expect(screen.getByLabelText("Walker pattern Planes")).toHaveProperty("value", "4");
    type("Walker pattern Planes", "2");
    type("Walker pattern Satellites per plane", "3");
    choose("Payload template", "sat12");
    fireEvent.click(screen.getByRole("button", { name: "Generate 6 satellites" }));
    expect(nodeIds(latest().scenario, "satellite")).toEqual(["sat11", "sat12", "sat13", "sat21", "sat22", "sat23"]);
    expect(nodeIds(latest().scenario, "gateway")).toHaveLength(3);
  });

  it("explains an invalid pattern and ignores unparsed text", () => {
    renderSection(ConstellationSection);
    type("Walker pattern Phasing F", "9");
    expect(screen.getByRole("button", { name: /Generate/ })).toHaveProperty("disabled", true);
    expect(screen.getByText(/phasing/)).toBeTruthy();
    type("Walker pattern Phasing F", "");
    expect(screen.getByRole("button", { name: /Generate/ })).toHaveProperty("disabled", true);
  });

  it("edits, adds and removes single satellites", () => {
    const { latest } = renderSection(ConstellationSection);
    type("sat11 RAAN (°)", "10");
    expect((node(latest(), "sat11").orbit as JsonObject).raan_deg).toBe(10);
    fireEvent.click(screen.getByRole("button", { name: "Add satellite" }));
    expect(nodeIds(latest().scenario, "satellite")).toContain("sat1");
    fireEvent.click(screen.getByRole("button", { name: "Remove sat11" }));
    expect(nodeIds(latest().scenario, "satellite")).not.toContain("sat11");
  });

  it("generates from a default payload without satellites", () => {
    const study = example();
    const { latest } = renderSection(ConstellationSection, { ...study, scenario: { ...study.scenario, nodes: nodes(study.scenario).filter((item) => item.kind !== "satellite") } });
    expect(screen.getByRole("button", { name: "Add satellite" })).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByRole("button", { name: /Generate/ }));
    expect(node(latest(), "sat11")).toMatchObject({ payload: "transparent", user_antenna: null });
    const table = screen.getByRole("table", { name: "Satellite orbits" });
    expect(within(table).getAllByRole("row")).toHaveLength(25);
  });
});

describe("RawJsonSection", () => {
  it("applies edited JSON and reports parse errors", () => {
    const { latest } = renderSection(RawJsonSection);
    fireEvent.change(screen.getByRole("combobox", { name: "File" }), { target: { value: "time_base" } });
    const text = screen.getByLabelText("Time base JSON text");
    fireEvent.change(text, { target: { value: "{ bad" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply JSON" }));
    expect(screen.getByRole("alert").textContent).toMatch(/time_base.json/);
    fireEvent.change(text, { target: { value: '{"epoch_utc": "2026-01-01T00:00:00Z", "window_s": 60, "step_s": 1}' } });
    fireEvent.click(screen.getByRole("button", { name: "Apply JSON" }));
    expect(latest().time_base.window_s).toBe(60);
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
