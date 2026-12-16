import { useMemo } from "react";

import type { PlanView } from "../api/types";
import { fitScale, viewCenter, viewSpan } from "../planView/frame";
import { globeLayout, nodeTraces, pathTraces, type Projection } from "../planView/traces";
import { PlotlyChart } from "./PlotlyChart";

export interface GlobeViewProps {
  view: PlanView;
  step: number;
  selectedCarrier: string | null;
  carriers: string[];
  projection: Projection;
}

export function GlobeView({ view, step, selectedCarrier, carriers, projection }: GlobeViewProps) {
  const center = useMemo(() => viewCenter(view), [view]);
  const scale = useMemo(() => fitScale(viewSpan(view, center)), [view, center]);
  const layout = useMemo(() => globeLayout({ projection, center, scale }), [projection, center, scale]);
  const data = useMemo(
    () => [...pathTraces(view, { step, selectedCarrier, carriers }), ...nodeTraces(view, step)],
    [view, step, selectedCarrier, carriers],
  );
  return <PlotlyChart data={data} layout={layout} label="Plan view globe" />;
}
