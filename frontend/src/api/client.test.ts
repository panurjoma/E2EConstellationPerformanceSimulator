import { describe, expect, it, vi } from "vitest";

import { PLAN_VIEW, RUN_RESULT, VALID_REPORT } from "../test/fixtures";
import { ApiError, createApiClient, errorMessage, requestJson } from "./client";

const STUDY = { scenario: { a: 1 }, plan: { b: 2 }, time_base: { c: 3 } };

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

describe("errorMessage", () => {
  it("returns a string detail", () => {
    expect(errorMessage({ detail: "bad input" }, { status: 400 })).toBe("bad input");
  });

  it("joins FastAPI field errors", () => {
    const body = { detail: [{ loc: ["body", "plan", "entries"], msg: "field required" }, {}] };
    expect(errorMessage(body, { status: 422 })).toBe("body.plan.entries: field required; : invalid");
  });

  it.each([null, "text", { detail: 3 }])("falls back to the status for %o", (body) => {
    expect(errorMessage(body, { status: 500 })).toBe("request failed with HTTP 500");
  });
});

describe("requestJson", () => {
  it("GETs without a body and strips trailing slashes from the base URL", async () => {
    const fetchFn = vi.fn(() => Promise.resolve(jsonResponse({ status: "ok" })));
    await expect(requestJson({ baseUrl: "http://api//", path: "/health", fetchFn })).resolves.toEqual({ status: "ok" });
    expect(fetchFn).toHaveBeenCalledWith("http://api/health", { method: "GET" });
  });

  it("POSTs the body as JSON", async () => {
    const fetchFn = vi.fn((_url: string, _init?: RequestInit) => Promise.resolve(jsonResponse(VALID_REPORT)));
    await requestJson({ baseUrl: "http://api", path: "/validate", body: STUDY, fetchFn });
    const init = fetchFn.mock.calls[0]?.[1];
    expect(init?.method).toBe("POST");
    expect(JSON.parse(init?.body as string)).toEqual(STUDY);
  });

  it("raises an ApiError with the validation report of a rejected plan", async () => {
    const fetchFn = () => Promise.resolve(jsonResponse({ detail: "plan rejected", validation: VALID_REPORT }, 422));
    const error = await requestJson({ baseUrl: "http://api", path: "/run", body: STUDY, fetchFn }).catch((failure: unknown) => failure);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 422, message: "plan rejected", validation: VALID_REPORT });
  });

  it("raises an ApiError without report for a body that is not JSON", async () => {
    const fetchFn = () => Promise.resolve(new Response("oops", { status: 500 }));
    await expect(requestJson({ baseUrl: "http://api", path: "/x", fetchFn })).rejects.toMatchObject({
      status: 500,
      message: "request failed with HTTP 500",
      validation: null,
    });
  });

  it("raises an ApiError with status 0 when the API is unreachable", async () => {
    const fetchFn = () => Promise.reject(new TypeError("Failed to fetch"));
    await expect(requestJson({ baseUrl: "http://api", path: "/health", fetchFn })).rejects.toMatchObject({
      status: 0,
      message: "E2EPS API unreachable at http://api: TypeError: Failed to fetch",
    });
  });
});

describe("createApiClient", () => {
  it("maps each method to its endpoint", async () => {
    const bodies: Record<string, unknown> = { "/health": { status: "ok", version: "1" }, "/validate": VALID_REPORT, "/plan-view": PLAN_VIEW, "/run": RUN_RESULT };
    const fetchFn = vi.fn((url: string) => Promise.resolve(jsonResponse(bodies[url.replace("http://api", "")])));
    const client = createApiClient({ baseUrl: "http://api", fetchFn });
    await expect(client.health()).resolves.toEqual({ status: "ok", version: "1" });
    await expect(client.validate(STUDY)).resolves.toEqual(VALID_REPORT);
    await expect(client.planView(STUDY)).resolves.toEqual(PLAN_VIEW);
    await expect(client.run(STUDY)).resolves.toEqual(RUN_RESULT);
    expect(fetchFn.mock.calls.map((call) => call[0])).toEqual(["http://api/health", "http://api/validate", "http://api/plan-view", "http://api/run"]);
  });

  it("maps the assistant turn and reset to their endpoints", async () => {
    const reply = { reply: "Done.", proposal: null, validation: null, errors: [] };
    const fetchFn = vi.fn((url: string, _init?: RequestInit) => Promise.resolve(url.endsWith("/reset") ? new Response(null, { status: 204 }) : jsonResponse(reply)));
    const client = createApiClient({ baseUrl: "http://api", fetchFn });
    await expect(client.assistant({ message: "Hi", draft: STUDY })).resolves.toEqual(reply);
    await expect(client.resetAssistant()).resolves.toBeUndefined();
    expect(fetchFn.mock.calls.map((call) => call[0])).toEqual(["http://api/assistant", "http://api/assistant/reset"]);
    expect(JSON.parse(String(fetchFn.mock.calls[0]![1]!.body))).toEqual({ message: "Hi", draft: STUDY });
  });

  it("uses the global fetch by default", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ status: "ok", version: "1" }));
    await createApiClient({ baseUrl: "http://api" }).health();
    expect(spy).toHaveBeenCalledOnce();
    spy.mockRestore();
  });
});
