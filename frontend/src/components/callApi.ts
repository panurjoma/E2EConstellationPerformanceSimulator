import { ApiError } from "../api/client";
import type { ValidationReport } from "../api/types";

export function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/** Runs an API action with a busy flag; a failure sets the error text and, for a rejected plan, its report. */
export async function callApi(
  action: () => Promise<void>,
  {
    setBusy,
    setError,
    setReport,
  }: { setBusy: (busy: boolean) => void; setError: (error: string | null) => void; setReport: (report: ValidationReport) => void },
): Promise<void> {
  setBusy(true);
  setError(null);
  try {
    await action();
  } catch (failure) {
    setError(messageOf(failure));
    if (failure instanceof ApiError && failure.validation) {
      setReport(failure.validation);
    }
  } finally {
    setBusy(false);
  }
}
