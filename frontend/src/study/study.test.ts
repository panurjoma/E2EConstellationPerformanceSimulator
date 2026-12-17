import { describe, expect, it, vi } from "vitest";

import { exampleFetch } from "../test/fixtures";
import { EXAMPLE_STUDIES, fileText, loadExampleStudy, parseStudyJson, readStudyFile, studyRequest } from "./study";

describe("parseStudyJson", () => {
  it("returns the JSON object", () => {
    expect(parseStudyJson('{"a": 1}', { name: "plan.json" })).toEqual({ a: 1 });
  });

  it("names the file when the text is not JSON", () => {
    expect(() => parseStudyJson("{", { name: "plan.json" })).toThrow(/^plan.json is not valid JSON: /);
  });

  it.each(["[]", "3", "null"])("rejects %s, which is not an object", (text) => {
    expect(() => parseStudyJson(text, { name: "plan.json" })).toThrow("plan.json must hold a JSON object");
  });
});

describe("fileText", () => {
  it("rejects when the reader fails", async () => {
    const original = FileReader.prototype.readAsText;
    FileReader.prototype.readAsText = function (this: FileReader) {
      this.onerror?.(new ProgressEvent("error") as ProgressEvent<FileReader>);
    };
    await expect(fileText(new Blob(["x"]))).rejects.toThrow("file could not be read");
    FileReader.prototype.readAsText = original;
  });
});

describe("readStudyFile", () => {
  it("reads and parses a file", async () => {
    const file = new File(['{"plan_id": "p"}'], "plan.json", { type: "application/json" });
    await expect(readStudyFile(file)).resolves.toEqual({ name: "plan.json", value: { plan_id: "p" } });
  });
});

describe("studyRequest", () => {
  const part = (value: Record<string, unknown>) => ({ name: "f.json", value });

  it("is null until all parts are loaded", () => {
    expect(studyRequest({ scenario: part({}), plan: part({}) })).toBeNull();
  });

  it("builds the request body", () => {
    expect(studyRequest({ scenario: part({ s: 1 }), plan: part({ p: 1 }), time_base: part({ t: 1 }) })).toEqual({
      scenario: { s: 1 },
      plan: { p: 1 },
      time_base: { t: 1 },
    });
  });
});

describe("loadExampleStudy", () => {
  it("loads the bundled golden study", async () => {
    const parts = await loadExampleStudy({ baseUrl: "/", fetchFn: exampleFetch });
    expect(parts.scenario.name).toBe("example scenario.json");
    expect(parts.plan.value.plan_id).toBe("golden-plan");
    expect(parts.time_base.value.step_s).toBe(10);
  });

  const SCENARIO_IDS: Record<string, string> = { basic: "golden-pass", constellation: "rivada-demo-24", caribbean: "rivada-caribbean-cruise" };

  it.each(EXAMPLE_STUDIES)("loads the $id example from its folder", async ({ id }) => {
    const parts = await loadExampleStudy({ baseUrl: "/", example: id, fetchFn: exampleFetch });
    expect(parts.scenario.value.scenario_id).toBe(SCENARIO_IDS[id]);
  });

  it("requests the files under the base URL", async () => {
    const fetchFn = vi.fn(exampleFetch);
    await loadExampleStudy({ baseUrl: "/app/", fetchFn });
    expect(fetchFn.mock.calls.map((call) => call[0])).toEqual(["/app/examples/basic/scenario.json", "/app/examples/basic/plan.json", "/app/examples/basic/time_base.json"]);
  });

  it("fails when an example is missing", async () => {
    const fetchFn = () => Promise.resolve(new Response("", { status: 404 }));
    await expect(loadExampleStudy({ baseUrl: "/", fetchFn })).rejects.toThrow("example scenario.json not found (HTTP 404)");
  });

  it("uses the global fetch by default", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockImplementation((input) => exampleFetch(String(input)));
    await expect(loadExampleStudy({ baseUrl: "/" })).resolves.toHaveProperty("plan");
    spy.mockRestore();
  });
});
