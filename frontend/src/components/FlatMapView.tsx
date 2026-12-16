import { useMemo } from "react";

import type { PlanView } from "../api/types";
import { fitScale, viewCenter, viewSpan } from "../planView/frame";
import { flatMapLayout, hopTraces, nodeTraces, orbitTraces } from "../planView/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface SceneProps {
  view: PlanView;
  step: number;
  selectedCarrier: string | null;
  carriers: string[];
  /** Satellites to draw at this step. */
  satellites: Set<string>;
  showOrbits: boolean;
}

/** Plotly equirectangular map of the plan view (ADR-E2EPS-036, 037). */
export function FlatMapView({ view, step, selectedCarrier, carriers, satellites, showOrbits }: SceneProps) {
  const center = useMemo(() => viewCenter(view), [view]);
  const scale = useMemo(() => fitScale(viewSpan(view, center)), [view, center]);
  const layout = useMemo(() => flatMapLayout({ center, scale }), [center, scale]);
  const data = useMemo(
    () => [
      ...(showOrbits ? orbitTraces(view, satellites) : []),
      ...hopTraces(view, { step, selectedCarrier, carriers }),
      ...nodeTraces(view, step, { satellites }),
    ],
    [view, step, selectedCarrier, carriers, satellites, showOrbits],
  );
  return <PlotlyChart data={data} layout={layout} label="Plan view flat map" />;
}
