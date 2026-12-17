import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { ApiClient } from "../../api/client";
import type { JsonObject, StudyRequest } from "../../api/types";
import { exampleFetch, fakeClient, VALID_REPORT, violation } from "../../test/fixtures";
import { useStudySession } from "../../study/useStudySession";
import { BuilderTab, SESSION_REFERENCE } from "./BuilderTab";

function Tab({ client, fetchFn = exampleFetch }: { client: ApiClient; fetchFn?: (input: string) => Promise<Response> }) {
  const session = useStudySession();
  return (
    <>
      <output aria-label="Shared step">{String(session.study?.time_base.step_s ?? "")}</output>
      <BuilderTab client={client} session={session} examplesBaseUrl="/" fetchFn={fetchFn} />
    </>
  );
}

const reference = () => screen.getByRole("combobox", { name: "Reference" });
const button = (name: string) => screen.getByRole("button", { name });

async function loadExample(client: ApiClient = fakeClient()) {
  render(<Tab client={client} />);
  fireEvent.click(button("Load reference"));
  await screen.findByRole("tablist", { name: "Builder sections" });
}

describe("BuilderTab", () => {
  it("starts empty with the session reference disabled", () => {
    render(<Tab client={fakeClient()} />);
    expect(screen.getByText("no reference loaded")).toBeTruthy();
    expect(within(reference()).getByRole("option", { name: "Study loaded in Scenario and plan" })).toHaveProperty("disabled", true);
    for (const name of ["Reset to reference", "Apply to study", "Download JSON"]) {
      expect(button(name)).toHaveProperty("disabled", true);
    }
  });

  it("validates the edited draft after a pause and resets to the reference", async () => {
    const validate = vi.fn(() => Promise.resolve({ ...VALID_REPORT, valid: false, violations: [violation({ message: "share too high" })] }));
    await loadExample(fakeClient({ validate }));
    expect(screen.getByText("example constellation")).toBeTruthy();
    expect(button("Reset to reference")).toHaveProperty("disabled", true);
    fireEvent.change(screen.getByLabelText("Carrier c1 Roll-off"), { target: { value: "0.2" } });
    expect(screen.getByText("example constellation · edited")).toBeTruthy();
    expect(screen.getByText("Validating…")).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/share too high/)).toBeTruthy(), { timeout: 2000 });
    const sent = validate.mock.calls.at(-1) as unknown as [StudyRequest];
    expect((sent[0].scenario.carriers as JsonObject[])[0]!.rolloff).toBe(0.2);
    fireEvent.click(button("Reset to reference"));
    expect(screen.getByLabelText("Carrier c1 Roll-off")).toHaveProperty("value", "0.1");
    expect(screen.getByText("example constellation")).toBeTruthy();
  });

  it("shows a malformed draft error", async () => {
    await loadExample(fakeClient({ validate: () => Promise.reject(new Error("422: plan.entries")) }));
    expect(await screen.findByText("422: plan.entries", {}, { timeout: 2000 })).toBeTruthy();
  });

  it("switches sections", async () => {
    await loadExample();
    for (const [tab, field] of [
      ["Plan entries and routes", "Entry carrier"],
      ["Assets", "Node id"],
      ["Constellation", "Walker pattern Planes"],
      ["Raw JSON", "Scenario JSON text"],
    ]) {
      fireEvent.click(screen.getByRole("tab", { name: tab }));
      expect(screen.getByRole("tab", { name: tab }).getAttribute("aria-selected")).toBe("true");
      expect(screen.getByLabelText(field!)).toBeTruthy();
    }
  });

  it("applies the draft to the shared study and reloads it as a reference", async () => {
    await loadExample();
    fireEvent.change(screen.getByLabelText("Time base Step (s)"), { target: { value: "20" } });
    fireEvent.click(button("Apply to study"));
    expect(screen.getByText(/Applied to the shared study/)).toBeTruthy();
    expect(screen.getByLabelText("Shared step").textContent).toBe("20");
    fireEvent.change(screen.getByLabelText("Time base Step (s)"), { target: { value: "30" } });
    expect(screen.queryByText(/Applied to the shared study/)).toBeNull();
    fireEvent.change(reference(), { target: { value: SESSION_REFERENCE } });
    fireEvent.click(button("Load reference"));
    expect(screen.getByText("loaded study")).toBeTruthy();
    expect(screen.getByLabelText("Time base Step (s)")).toHaveProperty("value", "20");
  });

  it("ignores the session reference while nothing is loaded", () => {
    render(<Tab client={fakeClient()} />);
    fireEvent.change(reference(), { target: { value: SESSION_REFERENCE } });
    fireEvent.click(button("Load reference"));
    expect(screen.getByText("no reference loaded")).toBeTruthy();
  });

  it("downloads the three study files", async () => {
    await loadExample();
    Object.assign(URL, { createObjectURL: vi.fn(() => "blob:x"), revokeObjectURL: vi.fn() });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    fireEvent.click(button("Download JSON"));
    expect(click.mock.contexts.map((anchor) => (anchor as HTMLAnchorElement).download)).toEqual(["scenario.json", "plan.json", "time_base.json"]);
    click.mockRestore();
  });

  it("reports a missing example", async () => {
    render(<Tab client={fakeClient()} fetchFn={() => Promise.resolve(new Response("", { status: 404 }))} />);
    fireEvent.click(button("Load reference"));
    expect((await screen.findByRole("alert")).textContent).toMatch(/404|scenario/);
  });

  it("loads an assistant proposal as the draft of the current reference, or as the reference when none is loaded", async () => {
    const study = (step: number): StudyRequest => ({ scenario: { nodes: [], carriers: [] }, plan: { entries: [] }, time_base: { epoch_utc: "2026-01-01T00:00:00Z", window_s: 60, step_s: step } });
    let next = study(5);
    const client = fakeClient({ assistant: () => Promise.resolve({ reply: "Done.", proposal: { ...next }, validation: VALID_REPORT, errors: [] }) });
    render(<Tab client={client} />);
    const ask = async (turn: number) => {
      fireEvent.change(screen.getByRole("textbox", { name: "Message to the assistant" }), { target: { value: "Go" } });
      fireEvent.click(button("Send"));
      await waitFor(() => expect(screen.getAllByRole("button", { name: "Load into builder" })).toHaveLength(turn));
      fireEvent.click(screen.getAllByRole("button", { name: "Load into builder" }).at(-1)!);
    };
    await ask(1);
    expect(await screen.findByText("assistant proposal")).toBeTruthy();
    fireEvent.click(button("Apply to study"));
    expect(screen.getByRole("status", { name: "Shared step" }).textContent).toBe("5");

    fireEvent.click(button("Load reference"));
    await screen.findByText("example constellation");
    next = study(7);
    await ask(2);
    expect(await screen.findByText("example constellation · edited")).toBeTruthy();
    expect(screen.getByText("Assistant proposal loaded into the builder draft.")).toBeTruthy();
    fireEvent.click(button("Apply to study"));
    expect(screen.getByRole("status", { name: "Shared step" }).textContent).toBe("7");
  });
});
