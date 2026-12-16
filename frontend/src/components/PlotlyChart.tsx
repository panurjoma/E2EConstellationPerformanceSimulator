import Plotly from "plotly.js-dist-min";
import type { Config, Data, Layout } from "plotly.js-dist-min";
import { useEffect, useRef } from "react";

export interface PlotlyChartProps {
  data: Data[];
  layout: Partial<Layout>;
  config?: Partial<Config>;
  label: string;
  /** CSS height of the chart; the default comes from the stylesheet. */
  height?: number;
}

const DEFAULT_CONFIG: Partial<Config> = { responsive: true, displaylogo: false };

/** Thin wrapper of ``Plotly.react``: redraws in place on new props and purges the plot on unmount. */
export function PlotlyChart({ data, layout, config = DEFAULT_CONFIG, label, height }: PlotlyChartProps) {
  const element = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (element.current) {
      void Plotly.react(element.current, data, layout, config);
    }
  }, [data, layout, config]);

  useEffect(() => {
    const node = element.current;
    return () => {
      if (node) {
        Plotly.purge(node);
      }
    };
  }, []);

  return <div ref={element} className="plotly-chart" style={height === undefined ? undefined : { height }} role="img" aria-label={label} />;
}
