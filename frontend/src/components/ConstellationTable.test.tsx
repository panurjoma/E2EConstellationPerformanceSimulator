import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ConstellationTable } from "./ConstellationTable";

const satellite = { id: "s1", altitudeM: 1.05e6, inclinationDeg: 89, raanDeg: 100.66, argLatitudeDeg: 15, payload: "transparent", interfaces: ["optical 1550 nm"] };

describe("ConstellationTable", () => {
  it("shows the satellites per plane with their orbit elements and payload", () => {
    render(
      <ConstellationTable
        planes={[
          { raanDeg: 100.66, inclinationDeg: 89, satellites: [satellite] },
          { raanDeg: null, inclinationDeg: null, satellites: [{ ...satellite, id: "s2", raanDeg: null, interfaces: [] }] },
        ]}
      />,
    );
    expect(screen.getByText("2 satellites in 2 planes")).toBeTruthy();
    expect(screen.getByText("Plane 1 · RAAN 100.66 ° · inclination 89.00 °")).toBeTruthy();
    expect(screen.getByText("Plane 2 · RAAN — · inclination —")).toBeTruthy();
    expect(screen.getAllByText("1050 km")).toHaveLength(2);
    expect(screen.getByText("optical 1550 nm")).toBeTruthy();
    expect(screen.getByText("s2").closest("tr")?.lastElementChild?.textContent).toBe("—");
  });

  it("explains a scenario without satellites", () => {
    render(<ConstellationTable planes={[]} />);
    expect(screen.getByText("The scenario has no satellites.")).toBeTruthy();
  });
});
