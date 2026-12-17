import type { PlanView, RunResult, ValidationReport } from "../api/types";
import type { StudyParts } from "./study";

/** Study shared by the tabs: the loaded files and the latest validation report, plan view and run of them. */
export interface Session {
  parts: StudyParts;
  report: ValidationReport | null;
  view: PlanView | null;
  run: RunResult | null;
}

export type SessionAction =
  | { type: "replace"; parts: StudyParts }
  | { type: "report"; report: ValidationReport }
  | { type: "view"; view: PlanView }
  | { type: "run"; run: RunResult };

export const EMPTY_SESSION: Session = { parts: {}, report: null, view: null, run: null };

/** Next session; new study files clear every result computed from the previous ones. */
export function sessionReducer(state: Session, action: SessionAction): Session {
  switch (action.type) {
    case "replace":
      return { ...EMPTY_SESSION, parts: action.parts };
    case "report":
      return { ...state, report: action.report };
    case "view":
      return { ...state, view: action.view };
    case "run":
      return { ...state, run: action.run };
  }
}

/** Step offsets of the session: the plan view's, else the run's (both come from the same time base). */
export function sessionOffsets(session: Session): number[] {
  return session.view?.offsets_s ?? session.run?.series.offsets_s ?? [];
}
