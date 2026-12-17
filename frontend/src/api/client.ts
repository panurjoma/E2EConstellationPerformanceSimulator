import type { AssistantReply, AssistantRequest, Health, PlanView, RunResult, StudyRequest, ValidationReport } from "./types";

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
  assistant(request: AssistantRequest): Promise<AssistantReply>;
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

export function createApiClient({ baseUrl, fetchFn = fetch }: { baseUrl: string; fetchFn?: FetchFn }): ApiClient {
  return {
    health: () => requestJson<Health>({ baseUrl, path: "/health", fetchFn }),
    validate: (study) => requestJson<ValidationReport>({ baseUrl, path: "/validate", body: study, fetchFn }),
    planView: (study) => requestJson<PlanView>({ baseUrl, path: "/plan-view", body: study, fetchFn }),
    run: (study) => requestJson<RunResult>({ baseUrl, path: "/run", body: study, fetchFn }),
    assistant: (request) => requestJson<AssistantReply>({ baseUrl, path: "/assistant", body: request, fetchFn }),
    resetAssistant: async () => {
      await requestJson<null>({ baseUrl, path: "/assistant/reset", body: {}, fetchFn });
    },
  };
}
