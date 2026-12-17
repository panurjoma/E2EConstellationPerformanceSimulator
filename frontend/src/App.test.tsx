import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "./App";
import { exampleFetch, fakeClient } from "./test/fixtures";

describe("App", () => {
  it("opens on the plan view tab and switches to the KPI tab", () => {
    render(<App apiUrl="http://api" examplesBaseUrl="/" client={fakeClient()} fetchFn={exampleFetch} />);
    expect(screen.getByText("API http://api")).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Scenario and plan" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("Load example")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "KPI dashboards" }));
    expect(screen.getByText(/Load a study in the Scenario and plan tab first/)).toBeTruthy();
    expect(screen.queryByText("Load example")).toBeNull();
  });

  it("keeps the loaded study and the run when switching tabs", async () => {
    render(<App apiUrl="http://api" examplesBaseUrl="/" client={fakeClient()} fetchFn={exampleFetch} />);
    fireEvent.click(screen.getByText("Load example"));
    await screen.findByText("example plan.json");
    fireEvent.click(screen.getByRole("tab", { name: "KPI dashboards" }));
    fireEvent.click(screen.getByText("Run"));
    expect(await screen.findByLabelText("KPI cards")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "Scenario and plan" }));
    expect(screen.getByText("example plan.json")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "KPI dashboards" }));
    expect(screen.getByLabelText("KPI cards")).toBeTruthy();
  });

  it("creates its API client when none is given", () => {
    render(<App apiUrl="http://api" examplesBaseUrl="/" />);
    expect(screen.getByRole("tablist")).toBeTruthy();
  });
});
