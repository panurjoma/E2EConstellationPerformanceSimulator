import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import { exampleFetch, fakeClient, PLAN_VIEW, violation } from "../test/fixtures";
import { PlanViewTab } from "./PlanViewTab";

async function loadExample(client = fakeClient()) {
  render(<PlanViewTab client={client} examplesBaseUrl="/" fetchFn={exampleFetch} />);
  fireEvent.click(screen.getByText("Load example"));
  await screen.findByText("example plan.json");
}

describe("PlanViewTab", () => {
  it("enables the actions only when the study is complete", async () => {
    render(<PlanViewTab client={fakeClient()} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    expect(screen.getByText("Validate")).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByText("Load example"));
    await waitFor(() => expect(screen.getByText("Validate")).toHaveProperty("disabled", false));
  });

  it("validates the study and shows the report", async () => {
    const validate = vi.fn(fakeClient().validate);
    await loadExample(fakeClient({ validate }));
    fireEvent.click(screen.getByText("Validate"));
    expect(await screen.findByText("Plan valid · 0 rejections · 1 flag")).toBeTruthy();
    expect(validate.mock.calls[0]?.[0].plan.plan_id).toBe("golden-plan");
  });

  it("shows an API error with the report of a rejected plan", async () => {
    const report = { valid: false, violations: [violation({})], counts: {} };
    const planView = () => Promise.reject(new ApiError({ status: 422, message: "plan rejected", validation: report }));
    await loadExample(fakeClient({ planView }));
    fireEvent.click(screen.getByText("Show plan view"));
    expect((await screen.findByRole("alert")).textContent).toBe("plan rejected");
    expect(screen.getByText("Plan rejected · 1 rejection · 0 flags")).toBeTruthy();
  });

  it("shows an error without report", async () => {
    await loadExample(fakeClient({ validate: () => Promise.reject("down") }));
    fireEvent.click(screen.getByText("Validate"));
    expect((await screen.findByRole("alert")).textContent).toBe("down");
    expect(screen.queryByLabelText("Validation")).toBeNull();
  });

  it("shows the plan view and plays, selects a carrier and switches projection", async () => {
    await loadExample();
    fireEvent.click(screen.getByText("Show plan view"));
    expect(await screen.findByText("Step 1/3 · t+0 s · 2026-01-01 00:00:00 UTC")).toBeTruthy();
    fireEvent.click(screen.getByLabelText("Next step"));
    expect(screen.getByText("Step 2/3 · t+10 s · 2026-01-01 00:00:10 UTC")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Carrier"), { target: { value: "c1" } });
    expect(screen.getByText("Plan entries of c1")).toBeTruthy();
    expect(screen.getByText("0").closest("tr")?.className).toBe("active");

    fireEvent.change(screen.getByLabelText("Projection"), { target: { value: "equirectangular" } });
    const layouts = vi.mocked(Plotly.react).mock.calls.map((call) => (call[2] as { geo: { projection: { type: string } } }).geo.projection.type);
    expect(layouts.at(-1)).toBe("equirectangular");
  });

  it("clears the plan view when a file is replaced", async () => {
    await loadExample();
    fireEvent.click(screen.getByText("Show plan view"));
    await screen.findByLabelText("Step control");
    const file = new File([JSON.stringify({ plan_id: "other", entries: [] })], "other.json");
    await act(async () => {
      fireEvent.change(screen.getByLabelText("Plan JSON"), { target: { files: [file] } });
    });
    await screen.findByText("other.json");
    expect(screen.queryByLabelText("Step control")).toBeNull();
  });

  it("shows a file that is not JSON as an error", async () => {
    render(<PlanViewTab client={fakeClient()} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    fireEvent.change(screen.getByLabelText("Scenario JSON"), { target: { files: [new File(["{"], "bad.json")] } });
    expect((await screen.findByRole("alert")).textContent).toMatch(/^bad.json is not valid JSON/);
  });

  it("shows a missing example as an error", async () => {
    render(<PlanViewTab client={fakeClient()} examplesBaseUrl="/" fetchFn={() => Promise.resolve(new Response("", { status: 404 }))} />);
    fireEvent.click(screen.getByText("Load example"));
    expect((await screen.findByRole("alert")).textContent).toBe("example scenario.json not found (HTTP 404)");
  });

  it("uses the scheduled carriers and no time when the study has no carriers or epoch", async () => {
    const client = fakeClient({ planView: () => Promise.resolve(PLAN_VIEW) });
    render(<PlanViewTab client={client} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    for (const [label, body] of [
      ["Scenario JSON", {}],
      ["Plan JSON", {}],
      ["Time base JSON", {}],
    ] as const) {
      await act(async () => {
        fireEvent.change(screen.getByLabelText(label), { target: { files: [new File([JSON.stringify(body)], `${label}.json`)] } });
      });
      await screen.findByText(`${label}.json`);
    }
    fireEvent.click(screen.getByText("Show plan view"));
    expect(await screen.findByText("Step 1/3 · t+0 s")).toBeTruthy();
    expect(screen.getAllByRole("option").map((option) => option.textContent)).toContain("All carriers");
  });
});
