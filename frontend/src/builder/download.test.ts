import { describe, expect, it, vi } from "vitest";

import { downloadText, studyFiles } from "./download";

describe("download", () => {
  it("gives one pretty JSON file per study part", () => {
    const files = studyFiles({ scenario: { a: 1 }, plan: {}, time_base: {} });
    expect(files.map((file) => file.name)).toEqual(["scenario.json", "plan.json", "time_base.json"]);
    expect(files[0]!.text).toBe('{\n  "a": 1\n}\n');
  });

  it("clicks a temporary link to the text", () => {
    const create = vi.fn(() => "blob:x");
    const revoke = vi.fn();
    Object.assign(URL, { createObjectURL: create, revokeObjectURL: revoke });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    downloadText("plan.json", "{}");
    expect(click).toHaveBeenCalledOnce();
    expect(click.mock.contexts[0]).toMatchObject({ download: "plan.json" });
    expect(revoke).toHaveBeenCalledWith("blob:x");
    click.mockRestore();
  });
});
