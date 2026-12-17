import { act, fireEvent, render, screen, within } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import { stepMarker } from "../kpi/traces";
import { useStudySession } from "../study/useStudySession";
import { fakeClient, RUN_RESULT, violation } from "../test/fixtures";
import { KpiTab } from "./KpiTab";

const PART = { name: "x.json", value: {} };
const PARTS = { scenario: { name: "scenario.json", value: { carriers: [{ id: "c1", modcod_table_id: "t" }], modcod_tables: [{ id: "t", bits_per_symbol: [0.5, 1, 2] }] } }, plan: PART, time_base: { name: "tb.json", value: { epoch_utc: "2026-01-01T00:00:00Z" } } };

function Tab({ client = fakeClient(), loaded = true }: { client?: ReturnType<typeof fakeClient>; loaded?: boolean }) {
  const session = useStudySession();
  return (
    <>
      <button type="button" onClick={() => session.replace(PARTS)} disabled={!loaded}>
        load
      </button>
      <KpiTab client={client} session={session} />
    </>
  );
}

function chart(label: string) {
  const element = screen.getByRole("img", { name: label });
  const calls = vi.mocked(Plotly.react).mock.calls.filter((call) => call[0] === element);
  return calls[calls.length - 1] ?? [];
}

async function runStudy(client = fakeClient()) {
  render(<Tab client={client} />);
  fireEvent.click(screen.getByText("load"));
  fireEvent.click(screen.getByText("Run"));
  await screen.findByLabelText("KPI cards");
}

describe("KpiTab", () => {
  it("asks for a study first", () => {
    render(<Tab />);
    expect(screen.getByText(/Load a study in the Scenario and plan tab first/)).toBeTruthy();
    expect(screen.queryByText("Run")).toBeNull();
  });

  it("runs the study and shows the whole-run KPIs with the run validation flags", async () => {
    const run = vi.fn(fakeClient().run);
    render(<Tab client={fakeClient({ run })} />);
    fireEvent.click(screen.getByText("load"));
    expect(screen.getByText("Run the study to compute its KPIs.")).toBeTruthy();
    fireEvent.click(screen.getByText("Run"));
    const cards = await screen.findByLabelText("KPI cards");
    expect(run.mock.calls[0]?.[0].time_base).toEqual(PARTS.time_base.value);
    expect(within(cards).getByText("Whole run")).toBeTruthy();
    expect(within(screen.getByLabelText("Availability")).getByText("100.0 %")).toBeTruthy();
    expect(screen.getByText("Plan valid · 0 rejections · 1 flag")).toBeTruthy();
    expect(screen.getByText("Select a carrier or terminal to see its MODCOD distribution.")).toBeTruthy();
    expect(screen.getByText("Run again")).toBeTruthy();
  });

  it("selects a carrier from the tables and labels its MODCOD chart from the scenario", async () => {
    await runStudy();
    fireEvent.click(within(screen.getByRole("table", { name: "Carrier KPIs" })).getByText("c1"));
    expect(within(screen.getByLabelText("KPI cards")).getByText("Carrier c1")).toBeTruthy();
    expect(chart("MODCOD chart")[1]).toMatchObject([{ x: ["0: 0.5 b/sym", "1: 1 b/sym", "2: 2 b/sym"], y: [0, 25, 75] }]);
    expect((chart("Throughput chart")[1] as { y: unknown }[])[0]?.y).toEqual([200, 100, null]);
  });

  it("selects a terminal from the scope selector", async () => {
    await runStudy();
    fireEvent.click(within(screen.getByRole("group", { name: "Scope" })).getByLabelText("Terminal ut2 on c2"));
    expect(within(screen.getByLabelText("KPI cards")).getByText("Terminal ut2 on c2")).toBeTruthy();
    expect((chart("SINR per terminal")[1] as { name: string }[]).map((trace) => trace.name)).toEqual(["ut2 (c2)"]);
  });

  it("compares several scopes side by side and overlays them on the charts", async () => {
    await runStudy();
    const tables = () => screen.getByRole("table", { name: "Carrier KPIs" });
    fireEvent.click(within(tables()).getByText("c1"));
    fireEvent.click(within(tables()).getByText("c2"));
    expect(screen.queryByLabelText("KPI cards")).toBeNull();
    const comparison = screen.getByRole("table", { name: "KPI comparison table" });
    expect(within(comparison).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual(["KPI", "Carrier c1", "Carrier c2"]);
    expect(within(within(comparison).getByText("Availability").closest("tr")!).getAllByRole("cell").map((cell) => cell.textContent)).toEqual(["100.0 %", "50.0 %"]);
    expect((chart("Throughput chart")[1] as { name: string }[]).map((trace) => trace.name)).toContain("Carrier c2 throughput");
    expect((chart("SINR per terminal")[1] as { name: string }[]).map((trace) => trace.name)).toEqual(["ut1 (c1)", "ut2 (c1)", "ut2 (c2)"]);
    expect(screen.getByText("Scope: 2 of 6 selected")).toBeTruthy();
    fireEvent.click(within(screen.getByRole("group", { name: "Scope" })).getByLabelText("Carrier c1"));
    expect(within(screen.getByLabelText("KPI cards")).getByText("Carrier c2")).toBeTruthy();
  });

  it("marks the shared step on the charts", async () => {
    await runStudy();
    expect(chart("Throughput chart")[2]).toMatchObject({ shapes: [stepMarker(0)] });
    act(() => {
      fireEvent.click(screen.getByLabelText("Next step"));
    });
    expect(chart("Throughput chart")[2]).toMatchObject({ shapes: [stepMarker(10)] });
    expect(chart("Utilisation heatmap")[2]).toMatchObject({ shapes: [stepMarker(10)] });
    expect(screen.getByText(/Step 2\/3 · t\+10 s · 2026-01-01 00:00:10 UTC/)).toBeTruthy();
  });

  it("shows the rejection report of a refused run", async () => {
    const report = { valid: false, violations: [violation({})], counts: {} };
    const run = () => Promise.reject(new ApiError({ status: 422, message: "plan rejected", validation: report }));
    render(<Tab client={fakeClient({ run })} />);
    fireEvent.click(screen.getByText("load"));
    fireEvent.click(screen.getByText("Run"));
    expect((await screen.findByRole("alert")).textContent).toBe("plan rejected");
    expect(screen.getByText("Plan rejected · 1 rejection · 0 flags")).toBeTruthy();
    expect(screen.queryByLabelText("KPI cards")).toBeNull();
  });

  it("falls back to the whole run when the scope is not in a new run", async () => {
    let result = RUN_RESULT;
    const client = fakeClient({ run: () => Promise.resolve(result) });
    await runStudy(client);
    fireEvent.click(within(screen.getByRole("group", { name: "Scope" })).getByLabelText("Carrier c2"));
    result = { ...RUN_RESULT, kpis: { ...RUN_RESULT.kpis, carriers: RUN_RESULT.kpis.carriers.slice(0, 1) } };
    fireEvent.click(screen.getByText("Run again"));
    expect(await within(screen.getByLabelText("KPI cards")).findByText("Whole run")).toBeTruthy();
  });

  it("has no asset section without an asset report", async () => {
    await runStudy(fakeClient({ run: () => Promise.resolve({ ...RUN_RESULT, kpis: { ...RUN_RESULT.kpis, assets: null, validation: null } }) }));
    expect(screen.queryByLabelText("Asset utilisation")).toBeNull();
    expect(screen.queryByLabelText("Validation")).toBeNull();
  });
});
