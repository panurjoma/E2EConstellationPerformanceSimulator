import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// Plotly needs a real browser (canvas, WebGL); the component tests check what is passed to it.
vi.mock("plotly.js-dist-min", () => ({ default: { react: vi.fn(() => Promise.resolve()), purge: vi.fn() } }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});
