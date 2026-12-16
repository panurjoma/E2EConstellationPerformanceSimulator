import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { linkRows } from "../planView/links";
import { ISL_VIEW } from "../test/fixtures";
import { LinksTable } from "./LinksTable";

describe("LinksTable", () => {
  it("lists the hops with their communication type, marking the active entries", () => {
    render(<LinksTable rows={linkRows(ISL_VIEW, { carrierId: "c3" })} activeEntryIndices={new Set([2])} />);
    expect(screen.getByText("sat1 → sat2").closest("tr")?.className).toBe("active");
    expect(screen.getByText("Optical").className).toBe("tech tech-optical");
    expect(screen.getAllByText("RF")).toHaveLength(2);
    expect(screen.getByText("1550 nm, 10 Gbps")).toBeTruthy();
  });

  it("leaves inactive rows unmarked", () => {
    render(<LinksTable rows={linkRows(ISL_VIEW, { carrierId: "c3" })} activeEntryIndices={new Set()} />);
    expect(screen.getByText("sat1 → sat2").closest("tr")?.className).toBe("");
  });

  it("explains an empty list", () => {
    render(<LinksTable rows={[]} activeEntryIndices={new Set()} />);
    expect(screen.getByText("No paths scheduled. Show the plan view to list the links.")).toBeTruthy();
  });
});
