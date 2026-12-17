import { useEffect, useState } from "react";

import type { ApiClient } from "../api/client";
import { ApiError } from "../api/client";
import type { StudyRequest, ValidationReport } from "../api/types";
import { messageOf } from "../components/callApi";

export interface DraftValidation {
  report: ValidationReport | null;
  /** Malformed study (422 field errors) or an unreachable API. */
  error: string | null;
  /** The shown answer belongs to an earlier draft (or none yet); a new one is on its way. */
  pending: boolean;
}

interface Answer {
  study: StudyRequest;
  report: ValidationReport | null;
  error: string | null;
}

export const VALIDATION_DELAY_MS = 600;

/** Validation of ``study``, sent ``delayMs`` after its last change; answers of superseded drafts are dropped. */
export function useDraftValidation(client: ApiClient, study: StudyRequest | null, delayMs = VALIDATION_DELAY_MS): DraftValidation {
  const [answer, setAnswer] = useState<Answer | null>(null);
  useEffect(() => {
    if (study === null) {
      return;
    }
    let current = true;
    const timer = setTimeout(() => {
      client.validate(study).then(
        (report) => current && setAnswer({ study, report, error: null }),
        (failure: unknown) =>
          current &&
          setAnswer({ study, report: failure instanceof ApiError && failure.validation ? failure.validation : null, error: messageOf(failure) }),
      );
    }, delayMs);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [client, study, delayMs]);
  if (study === null) {
    return { report: null, error: null, pending: false };
  }
  return { report: answer?.report ?? null, error: answer?.error ?? null, pending: answer?.study !== study };
}
