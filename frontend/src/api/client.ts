import type {
  AssistantProgress,
  AssistantReply,
  AssistantRequest,
  AssistantStreamEvent,
  Health, PlanView, RunResult, StudyRequest, ValidationReport } from "./types";

export type FetchFn = (input: string, init?: RequestInit) => Promise<Response>;

/** Failed API call: HTTP status, readable message and, for a rejected plan, its validation report. */
export class ApiError extends Error {
  readonly status: number;
  readonly validation: ValidationReport | null;

  constructor({ status, message, validation = null }: { status: number; message: string; validation?: ValidationReport | null }) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.validation = validation;
  }
}

export interface ApiClient {
  health(): Promise<Health>;
  validate(study: StudyRequest): Promise<ValidationReport>;
  planView(study: StudyRequest): Promise<PlanView>;
  run(study: StudyRequest): Promise<RunResult>;
  /** One assistant turn through the streamed endpoint; ``onProgress`` receives the agent's live steps. */
  assistant(request: AssistantRequest, onProgress?: (progress: AssistantProgress) => void): Promise<AssistantReply>;
  resetAssistant(): Promise<void>;
}

interface FieldError {
  loc?: (string | number)[];
  msg?: string;
}

/** Readable text of an error body: a string ``detail`` or the field errors FastAPI gives for a malformed body. */
export function errorMessage(body: unknown, { status }: { status: number }): string {
  const detail = typeof body === "object" && body !== null ? (body as { detail?: unknown }).detail : undefined;
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return (detail as FieldError[]).map((error) => `${(error.loc ?? []).join(".")}: ${error.msg ?? "invalid"}`).join("; ");
  }
  return `request failed with HTTP ${status}`;
}

function rejectedValidation(body: unknown): ValidationReport | null {
  const validation = typeof body === "object" && body !== null ? (body as { validation?: unknown }).validation : undefined;
  return typeof validation === "object" && validation !== null ? (validation as ValidationReport) : null;
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

/** Calls ``path`` and returns its JSON body, or throws an ``ApiError``. */
export async function requestJson<T>({
  baseUrl,
  path,
  body,
  fetchFn,
}: {
  baseUrl: string;
  path: string;
  body?: unknown;
  fetchFn: FetchFn;
}): Promise<T> {
  const init: RequestInit =
    body === undefined
      ? { method: "GET" }
      : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let response: Response;
  try {
    response = await fetchFn(`${baseUrl.replace(/\/+$/, "")}${path}`, init);
  } catch (error) {
    throw new ApiError({ status: 0, message: `E2EPS API unreachable at ${baseUrl}: ${String(error)}` });
  }
  const payload = await readJson(response);
  if (!response.ok) {
    throw new ApiError({
      status: response.status,
      message: errorMessage(payload, { status: response.status }),
      validation: rejectedValidation(payload),
    });
  }
  return payload as T;
}

/** Complete lines of an NDJSON ``buffer`` and the unfinished ``rest`` to prepend to the next chunk. */
export function splitNdjson(buffer: string): { lines: string[]; rest: string } {
  const parts = buffer.split("\n");
  const rest = parts.pop() ?? "";
  return { lines: parts.filter((line) => line.trim() !== ""), rest };
}

/** Applies one stream ``line``: forwards progress and returns ``null``, returns the reply, or throws the error. */
export function readStreamLine(line: string, onProgress?: (progress: AssistantProgress) => void): AssistantReply | null {
  const event = JSON.parse(line) as AssistantStreamEvent;
  if (event.type === "progress") {
    onProgress?.({ kind: event.kind, text: event.text });
    return null;
  }
  if (event.type === "error") {
    throw new ApiError({ status: 503, message: event.detail });
  }
  return event.reply;
}

async function* bodyChunks(response: Response): AsyncGenerator<string> {
  if (response.body === null) {
    yield await response.text();
    return;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) {
      yield decoder.decode();
      return;
    }
    yield decoder.decode(value, { stream: true });
  }
}

/** Streams an assistant turn from ``POST /assistant/stream`` (ADR-E2EPS-042). */
export async function streamAssistant({
  baseUrl,
  request,
  onProgress,
  fetchFn,
}: {
  baseUrl: string;
  request: AssistantRequest;
  onProgress?: (progress: AssistantProgress) => void;
  fetchFn: FetchFn;
}): Promise<AssistantReply> {
  const url = `${baseUrl.replace(/\/+$/, "")}/assistant/stream`;
  let response: Response;
  try {
    response = await fetchFn(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request) });
  } catch (error) {
    throw new ApiError({ status: 0, message: `E2EPS API unreachable at ${baseUrl}: ${String(error)}` });
  }
  if (!response.ok) {
    const payload = await readJson(response);
    throw new ApiError({ status: response.status, message: errorMessage(payload, { status: response.status }) });
  }
  let buffer = "";
  for await (const chunk of bodyChunks(response)) {
    const { lines, rest } = splitNdjson(buffer + chunk);
    buffer = rest;
    for (const line of lines) {
      const reply = readStreamLine(line, onProgress);
      if (reply !== null) {
        return reply;
      }
    }
  }
  const last = buffer.trim() === "" ? null : readStreamLine(buffer, onProgress);
  if (last === null) {
    throw new ApiError({ status: 502, message: "The assistant stream ended without a reply" });
  }
  return last;
}

export function createApiClient({ baseUrl, fetchFn = fetch }: { baseUrl: string; fetchFn?: FetchFn }): ApiClient {
  return {
    health: () => requestJson<Health>({ baseUrl, path: "/health", fetchFn }),
    validate: (study) => requestJson<ValidationReport>({ baseUrl, path: "/validate", body: study, fetchFn }),
    planView: (study) => requestJson<PlanView>({ baseUrl, path: "/plan-view", body: study, fetchFn }),
    run: (study) => requestJson<RunResult>({ baseUrl, path: "/run", body: study, fetchFn }),
    assistant: (request, onProgress) => streamAssistant({ baseUrl, request, onProgress, fetchFn }),
    resetAssistant: async () => {
      await requestJson<null>({ baseUrl, path: "/assistant/reset", body: {}, fetchFn });
    },
  };
}
