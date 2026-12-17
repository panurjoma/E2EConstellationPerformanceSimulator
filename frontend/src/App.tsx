import { useEffect, useMemo, useState } from "react";

import satelliteIcon from "./assets/satellite.svg";
import { createApiClient, type ApiClient } from "./api/client";
import { BuilderTab } from "./components/builder/BuilderTab";
import { KpiTab } from "./components/KpiTab";
import { PlanViewTab } from "./components/PlanViewTab";
import { useStudySession } from "./study/useStudySession";

const TABS = [
  { id: "builder", label: "Study builder" },
  { id: "plan", label: "Scenario and plan" },
  { id: "kpis", label: "KPI dashboards" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export interface AppProps {
  apiUrl: string;
  examplesBaseUrl: string;
  client?: ApiClient;
  fetchFn?: (input: string) => Promise<Response>;
}

export function App({ apiUrl, examplesBaseUrl, client, fetchFn }: AppProps) {
  const [tab, setTab] = useState<TabId>("plan");
  const api = useMemo(() => client ?? createApiClient({ baseUrl: apiUrl }), [client, apiUrl]);
  const session = useStudySession();
  // Every tab stays mounted so their view state survives a switch; Plotly and the globe resize to the shown tab.
  useEffect(() => {
    window.dispatchEvent(new Event("resize"));
  }, [tab]);
  return (
    <div className="app">
      <header>
        <img className="brand-logo" src={satelliteIcon} alt="" aria-hidden="true" />
        <h1>E2E Constellation Performance Simulator</h1>
        <span className="muted">API {apiUrl}</span>
      </header>
      <nav role="tablist">
        {TABS.map((item) => (
          <button key={item.id} type="button" role="tab" aria-selected={tab === item.id} onClick={() => setTab(item.id)}>
            <img className="tab-icon" src={satelliteIcon} alt="" aria-hidden="true" />
            {item.label}
          </button>
        ))}
      </nav>
      <main>
        <div role="tabpanel" aria-label="Study builder" hidden={tab !== "builder"}>
          <BuilderTab client={api} session={session} examplesBaseUrl={examplesBaseUrl} fetchFn={fetchFn} />
        </div>
        <div role="tabpanel" aria-label="Scenario and plan" hidden={tab !== "plan"}>
          <PlanViewTab client={api} session={session} examplesBaseUrl={examplesBaseUrl} fetchFn={fetchFn} />
        </div>
        <div role="tabpanel" aria-label="KPI dashboards" hidden={tab !== "kpis"}>
          <KpiTab client={api} session={session} />
        </div>
      </main>
    </div>
  );
}
