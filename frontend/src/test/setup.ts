import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

import { globeInstances } from "./globeMock";

// Plotly needs a real browser (canvas, WebGL); the component tests check what is passed to it.
vi.mock("plotly.js-dist-min", () => ({ default: { react: vi.fn(() => Promise.resolve()), purge: vi.fn() } }));
// globe.gl renders with three.js (WebGL); the fake records the configuration and data instead.
vi.mock("globe.gl", async () => ({ default: (await import("./globeMock")).FakeGlobe }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  globeInstances.length = 0;
});
