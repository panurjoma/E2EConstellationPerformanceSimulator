import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import { VALID_REPORT } from "../test/fixtures";
import { callApi, messageOf } from "./callApi";

function handlers() {
  return { setBusy: vi.fn(), setError: vi.fn(), setReport: vi.fn() };
}

describe("messageOf", () => {
  it("reads an error message or stringifies anything else", () => {
    expect(messageOf(new Error("boom"))).toBe("boom");
    expect(messageOf(404)).toBe("404");
  });
});

describe("callApi", () => {
  it("clears the error and toggles busy around a successful action", async () => {
    const on = handlers();
    await callApi(() => Promise.resolve(), on);
    expect(on.setBusy.mock.calls).toEqual([[true], [false]]);
    expect(on.setError.mock.calls).toEqual([[null]]);
    expect(on.setReport).not.toHaveBeenCalled();
  });

  it("sets the error and the report of a rejected plan", async () => {
    const on = handlers();
    await callApi(() => Promise.reject(new ApiError({ status: 422, message: "rejected", validation: VALID_REPORT })), on);
    expect(on.setError).toHaveBeenLastCalledWith("rejected");
    expect(on.setReport).toHaveBeenCalledWith(VALID_REPORT);
    expect(on.setBusy).toHaveBeenLastCalledWith(false);
  });

  it("sets only the error when there is no report", async () => {
    const on = handlers();
    await callApi(() => Promise.reject(new ApiError({ status: 500, message: "down" })), on);
    expect(on.setError).toHaveBeenLastCalledWith("down");
    expect(on.setReport).not.toHaveBeenCalled();
  });
});
