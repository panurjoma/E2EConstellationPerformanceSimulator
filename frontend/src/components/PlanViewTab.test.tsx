import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import Plotly from "plotly.js-dist-min";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import { exampleFetch, fakeClient, ISL_VIEW, PLAN_VIEW, violation } from "../test/fixtures";
import { globeInstances, lastCall } from "../test/globeMock";
import { useStudySession } from "../study/useStudySession";
import { PlanViewTab, type PlanViewTabProps } from "./PlanViewTab";

function Tab(props: Omit<PlanViewTabProps, "session">) {
  return <PlanViewTab session={useStudySession()} {...props} />;
}

async function loadExample(client = fakeClient()) {
  render(<Tab client={client} examplesBaseUrl="/" fetchFn={exampleFetch} />);
  fireEvent.click(screen.getByText("Load example"));
  await screen.findByText("example plan.json");
}

describe("PlanViewTab", () => {
  it("enables the actions only when the study is complete", async () => {
    render(<Tab client={fakeClient()} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    expect(screen.getByText("Validate")).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByText("Load example"));
    await waitFor(() => expect(screen.getByText("Validate")).toHaveProperty("disabled", false));
  });

  it("validates the study and shows the report", async () => {
    const validate = vi.fn(fakeClient().validate);
    await loadExample(fakeClient({ validate }));
    fireEvent.click(screen.getByText("Validate"));
    expect(await screen.findByText("Plan valid · 0 rejections · 1 flag")).toBeTruthy();
    expect(validate.mock.calls[0]?.[0].plan.plan_id).toBe("rivada-demo-plan");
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

  it("loads the basic example when selected", async () => {
    const validate = vi.fn(fakeClient().validate);
    render(<Tab client={fakeClient({ validate })} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    fireEvent.change(screen.getByLabelText("Example"), { target: { value: "basic" } });
    fireEvent.click(screen.getByText("Load example"));
    await screen.findByText("example plan.json");
    fireEvent.click(screen.getByText("Validate"));
    await screen.findByLabelText("Validation");
    expect(validate.mock.calls[0]?.[0].plan.plan_id).toBe("golden-plan");
  });

  it("shows the plan view on the 3D globe, filters satellites, hides orbits and switches to the flat map", async () => {
    await loadExample(fakeClient({ planView: () => Promise.resolve(ISL_VIEW) }));
    fireEvent.click(screen.getByText("Show plan view"));
    await screen.findByLabelText("Step control");
    await waitFor(() => expect(globeInstances[0]).toBeDefined());
    expect(lastCall(globeInstances[0]!, "globeImageUrl")).toEqual(["/textures/earth-blue-marble.jpg"]);
    const nodeIds = () => (lastCall(globeInstances[0]!, "htmlElementsData")?.[0] as { id: string }[]).map((node) => node.id);
    const pathKinds = () => new Set((lastCall(globeInstances[0]!, "pathsData")?.[0] as { kind: string }[]).map((path) => path.kind));
    expect(nodeIds()).toContain("sat2");
    expect(pathKinds().has("orbit")).toBe(true);

    fireEvent.click(screen.getByLabelText("Next step"));
    fireEvent.change(screen.getByLabelText("Satellites"), { target: { value: "in_use" } });
    expect(nodeIds()).not.toContain("sat2");
    fireEvent.click(screen.getByLabelText("Show orbits"));
    expect(pathKinds().has("orbit")).toBe(false);

    fireEvent.click(screen.getByRole("tab", { name: "Links" }));
    expect(screen.getByText("sat1 → sat2")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "Constellation" }));
    expect(screen.getByText("24 satellites in 4 planes")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("View"), { target: { value: "flat" } });
    expect(screen.getByRole("img", { name: "Plan view flat map" })).toBeTruthy();
    const layouts = vi.mocked(Plotly.react).mock.calls.map((call) => (call[2] as { geo: { projection: { type: string } } }).geo.projection.type);
    expect(layouts.at(-1)).toBe("equirectangular");
  });

  it("shows the plan view and plays and selects a carrier", async () => {
    await loadExample();
    fireEvent.click(screen.getByText("Show plan view"));
    expect(await screen.findByText("Step 1/3 · t+0 s · 2026-01-01 00:00:00 UTC")).toBeTruthy();
    fireEvent.click(screen.getByLabelText("Next step"));
    expect(screen.getByText("Step 2/3 · t+10 s · 2026-01-01 00:00:10 UTC")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Carrier"), { target: { value: "c1" } });
    expect(screen.getByText("Plan entries of c1")).toBeTruthy();
    expect(screen.getByText("0").closest("tr")?.className).toBe("active");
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
    render(<Tab client={fakeClient()} examplesBaseUrl="/" fetchFn={exampleFetch} />);
    fireEvent.change(screen.getByLabelText("Scenario JSON"), { target: { files: [new File(["{"], "bad.json")] } });
    expect((await screen.findByRole("alert")).textContent).toMatch(/^bad.json is not valid JSON/);
  });

  it("shows a missing example as an error", async () => {
    render(<Tab client={fakeClient()} examplesBaseUrl="/" fetchFn={() => Promise.resolve(new Response("", { status: 404 }))} />);
    fireEvent.click(screen.getByText("Load example"));
    expect((await screen.findByRole("alert")).textContent).toBe("example scenario.json not found (HTTP 404)");
  });

  it("uses the scheduled carriers and no time when the study has no carriers or epoch", async () => {
    const client = fakeClient({ planView: () => Promise.resolve(PLAN_VIEW) });
    render(<Tab client={client} examplesBaseUrl="/" fetchFn={exampleFetch} />);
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
