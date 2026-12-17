import { describe, expect, it, vi } from "vitest";

import { PLAN_VIEW, RUN_RESULT, VALID_REPORT } from "../test/fixtures";
import { ApiError, createApiClient, errorMessage, readStreamLine, requestJson, splitNdjson, streamAssistant } from "./client";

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
    const stream = `${JSON.stringify({ type: "reply", reply })}\n`;
    const fetchFn = vi.fn((url: string, _init?: RequestInit) => Promise.resolve(new Response(url.endsWith("/reset") ? null : stream, { status: url.endsWith("/reset") ? 204 : 200 })));
    const client = createApiClient({ baseUrl: "http://api", fetchFn });
    await expect(client.assistant({ message: "Hi", draft: STUDY })).resolves.toEqual(reply);
    await expect(client.resetAssistant()).resolves.toBeUndefined();
    expect(fetchFn.mock.calls.map((call) => call[0])).toEqual(["http://api/assistant/stream", "http://api/assistant/reset"]);
    expect(JSON.parse(String(fetchFn.mock.calls[0]![1]!.body))).toEqual({ message: "Hi", draft: STUDY });
  });

  it("uses the global fetch by default", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ status: "ok", version: "1" }));
    await createApiClient({ baseUrl: "http://api" }).health();
    expect(spy).toHaveBeenCalledOnce();
    spy.mockRestore();
  });
});

const REPLY = { reply: "Done.", proposal: null, validation: null, errors: [] };

/** Response whose body arrives in the given chunks, as a streamed NDJSON body does. */
function chunkedResponse(chunks: string[]): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      chunks.forEach((chunk) => controller.enqueue(encoder.encode(chunk)));
      controller.close();
    },
  });
  return new Response(body, { status: 200 });
}

describe("splitNdjson", () => {
  it("returns complete lines and keeps the unfinished rest", () => {
    expect(splitNdjson('{"a":1}\n\n{"b"')).toEqual({ lines: ['{"a":1}'], rest: '{"b"' });
    expect(splitNdjson("")).toEqual({ lines: [], rest: "" });
  });
});

describe("readStreamLine", () => {
  it("forwards progress, returns the reply and throws the error", () => {
    const onProgress = vi.fn();
    expect(readStreamLine('{"type":"progress","kind":"tool","text":"Reading a.py"}', onProgress)).toBeNull();
    expect(onProgress).toHaveBeenCalledWith({ kind: "tool", text: "Reading a.py" });
    expect(readStreamLine(JSON.stringify({ type: "reply", reply: REPLY }))).toEqual(REPLY);
    expect(readStreamLine('{"type":"progress","kind":"delta","text":"x"}')).toBeNull();
    expect(() => readStreamLine('{"type":"error","detail":"not signed in"}')).toThrow(new ApiError({ status: 503, message: "not signed in" }));
  });
});

describe("streamAssistant", () => {
  const request = { message: "Hi", draft: null };

  it("reassembles lines split across chunks and reports progress in order", async () => {
    const progress = JSON.stringify({ type: "progress", kind: "intent", text: "Drafting" });
    const reply = JSON.stringify({ type: "reply", reply: REPLY });
    const fetchFn = vi.fn(() => Promise.resolve(chunkedResponse([progress.slice(0, 10), `${progress.slice(10)}\n${reply.slice(0, 5)}`, `${reply.slice(5)}\n`])));
    const onProgress = vi.fn();
    await expect(streamAssistant({ baseUrl: "http://api/", request, onProgress, fetchFn })).resolves.toEqual(REPLY);
    expect(onProgress).toHaveBeenCalledWith({ kind: "intent", text: "Drafting" });
    expect(fetchFn.mock.calls[0]).toEqual(["http://api/assistant/stream", expect.objectContaining({ method: "POST" })]);
  });

  it("reads a last line without a newline", async () => {
    const fetchFn = vi.fn(() => Promise.resolve(chunkedResponse([JSON.stringify({ type: "reply", reply: REPLY })])));
    await expect(streamAssistant({ baseUrl: "http://api", request, fetchFn })).resolves.toEqual(REPLY);
  });

  it("fails when the stream ends without a reply", async () => {
    const fetchFn = vi.fn(() => Promise.resolve(chunkedResponse(['{"type":"progress","kind":"tool","text":"x"}\n'])));
    await expect(streamAssistant({ baseUrl: "http://api", request, fetchFn })).rejects.toThrow("ended without a reply");
  });

  it("reads a body without a stream", async () => {
    const response = { ok: true, status: 200, body: null, text: () => Promise.resolve(`${JSON.stringify({ type: "reply", reply: REPLY })}\n`) };
    const fetchFn = vi.fn(() => Promise.resolve(response as unknown as Response));
    await expect(streamAssistant({ baseUrl: "http://api", request, fetchFn })).resolves.toEqual(REPLY);
  });

  it("reports HTTP errors and an unreachable API", async () => {
    const failing = vi.fn(() => Promise.resolve(jsonResponse({ detail: "message: too short" }, 422)));
    await expect(streamAssistant({ baseUrl: "http://api", request, fetchFn: failing })).rejects.toThrow("message: too short");
    const down = vi.fn(() => Promise.reject(new Error("refused")));
    await expect(streamAssistant({ baseUrl: "http://api", request, fetchFn: down })).rejects.toThrow("E2EPS API unreachable at http://api");
  });
});
