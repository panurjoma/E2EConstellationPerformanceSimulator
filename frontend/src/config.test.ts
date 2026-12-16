import { describe, expect, it } from "vitest";

import { apiBaseUrl, DEFAULT_API_URL } from "./config";

describe("apiBaseUrl", () => {
  it("uses VITE_E2EPS_API_URL when set", () => {
    expect(apiBaseUrl({ VITE_E2EPS_API_URL: " http://host:9000 " })).toBe("http://host:9000");
  });

  it.each([{}, { VITE_E2EPS_API_URL: "" }, { VITE_E2EPS_API_URL: true }])("falls back to the local API for %o", (env) => {
    expect(apiBaseUrl(env)).toBe(DEFAULT_API_URL);
  });
});
