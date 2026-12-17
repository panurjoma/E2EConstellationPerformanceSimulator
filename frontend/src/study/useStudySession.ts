import { type Dispatch, useCallback, useMemo, useReducer } from "react";

import type { PlanView, RunResult, StudyRequest, ValidationReport } from "../api/types";
import type { PlaybackAction, PlaybackState } from "../planView/playback";
import { usePlayback } from "../planView/usePlayback";
import { EMPTY_SESSION, type Session, sessionOffsets, sessionReducer } from "./session";
import { studyRequest, type StudyParts } from "./study";

export interface StudySession {
  session: Session;
  /** Request body of the complete study, ``null`` while a file is missing. */
  study: StudyRequest | null;
  offsets: number[];
  /** Playback state with the step clamped to the offsets. */
  playback: PlaybackState;
  dispatchPlayback: Dispatch<PlaybackAction>;
  replace(parts: StudyParts): void;
  setReport(report: ValidationReport): void;
  setView(view: PlanView): void;
  setRun(run: RunResult): void;
}

/** Session and playback step shared by the tabs; replacing the files clears the results and rewinds playback. */
export function useStudySession(): StudySession {
  const [session, dispatch] = useReducer(sessionReducer, EMPTY_SESSION);
  const offsets = sessionOffsets(session);
  const { state, dispatch: dispatchPlayback } = usePlayback(offsets.length);
  const study = useMemo(() => studyRequest(session.parts), [session.parts]);

  const replace = useCallback(
    (parts: StudyParts) => {
      dispatch({ type: "replace", parts });
      dispatchPlayback({ type: "pause" });
      dispatchPlayback({ type: "seek", step: 0 });
    },
    [dispatchPlayback],
  );
  const setReport = useCallback((report: ValidationReport) => dispatch({ type: "report", report }), []);
  const setView = useCallback((view: PlanView) => dispatch({ type: "view", view }), []);
  const setRun = useCallback((run: RunResult) => dispatch({ type: "run", run }), []);

  const playback = { ...state, step: Math.min(state.step, Math.max(offsets.length - 1, 0)) };
  return { session, study, offsets, playback, dispatchPlayback, replace, setReport, setView, setRun };
}
