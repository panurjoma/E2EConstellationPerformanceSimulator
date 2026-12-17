import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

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
    const panel = (name: string) => document.querySelector(`[role="tabpanel"][aria-label="${name}"]`) as HTMLElement;
    expect(panel("Scenario and plan").hidden).toBe(true);
    expect(panel("KPI dashboards").hidden).toBe(false);
  });

  it("shows the satellite logo in the header and on every tab", () => {
    render(<App apiUrl="http://api" examplesBaseUrl="/" client={fakeClient()} fetchFn={exampleFetch} />);
    expect(document.querySelector("header img.brand-logo")).toBeTruthy();
    for (const tab of screen.getAllByRole("tab")) expect(tab.querySelector("img.tab-icon")).toBeTruthy();
  });

  it("keeps the plan view settings when switching tabs", () => {
    render(<App apiUrl="http://api" examplesBaseUrl="/" client={fakeClient()} fetchFn={exampleFetch} />);
    const selector = screen.getAllByRole("combobox")[0] as HTMLSelectElement;
    const other = Array.from(selector.options).find((option) => !option.selected);
    fireEvent.change(selector, { target: { value: other?.value } });
    fireEvent.click(screen.getByRole("tab", { name: "KPI dashboards" }));
    fireEvent.click(screen.getByRole("tab", { name: "Scenario and plan" }));
    expect((screen.getAllByRole("combobox")[0] as HTMLSelectElement).value).toBe(other?.value);
  });

  it("resizes the charts when the shown tab changes", () => {
    const listener = vi.fn();
    window.addEventListener("resize", listener);
    render(<App apiUrl="http://api" examplesBaseUrl="/" client={fakeClient()} fetchFn={exampleFetch} />);
    fireEvent.click(screen.getByRole("tab", { name: "KPI dashboards" }));
    window.removeEventListener("resize", listener);
    expect(listener).toHaveBeenCalledTimes(2);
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
