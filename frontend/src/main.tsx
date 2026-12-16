import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { apiBaseUrl } from "./config";
import "./styles.css";

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App apiUrl={apiBaseUrl(import.meta.env)} examplesBaseUrl={import.meta.env.BASE_URL} />
  </StrictMode>,
);
