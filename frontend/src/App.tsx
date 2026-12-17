import { useMemo, useState } from "react";

import { createApiClient, type ApiClient } from "./api/client";
import { KpiTab } from "./components/KpiTab";
import { PlanViewTab } from "./components/PlanViewTab";
import { useStudySession } from "./study/useStudySession";

const TABS = [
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
  return (
    <div className="app">
      <header>
        <h1>E2E Constellation Performance Simulator</h1>
        <span className="muted">API {apiUrl}</span>
      </header>
      <nav role="tablist">
        {TABS.map((item) => (
          <button key={item.id} type="button" role="tab" aria-selected={tab === item.id} onClick={() => setTab(item.id)}>
            {item.label}
          </button>
        ))}
      </nav>
      <main>
        {tab === "plan" ? (
          <PlanViewTab client={api} session={session} examplesBaseUrl={examplesBaseUrl} fetchFn={fetchFn} />
        ) : (
          <KpiTab client={api} session={session} />
        )}
      </main>
    </div>
  );
}
