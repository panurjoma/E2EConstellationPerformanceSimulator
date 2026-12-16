import { describe, expect, it } from "vitest";

import { arcAround, bearingDeg, breakAtAntimeridian, destinationPoint, EARTH_RADIUS_KM } from "./geo";

const QUARTER_KM = (Math.PI / 2) * EARTH_RADIUS_KM;

describe("bearingDeg", () => {
  it("measures clockwise from north in [0, 360)", () => {
    expect(bearingDeg({ lat: 0, lon: 0 }, { lat: 10, lon: 0 })).toBeCloseTo(0);
    expect(bearingDeg({ lat: 0, lon: 0 }, { lat: 0, lon: 10 })).toBeCloseTo(90);
    expect(bearingDeg({ lat: 0, lon: 0 }, { lat: 0, lon: -10 })).toBeCloseTo(270);
  });
});

describe("destinationPoint", () => {
  it("travels along the bearing on the sphere", () => {
    const north = destinationPoint({ lat: 0, lon: 0 }, { bearing: 0, distanceKm: QUARTER_KM / 9 });
    expect(north.lat).toBeCloseTo(10);
    expect(north.lon).toBeCloseTo(0);
    const east = destinationPoint({ lat: 0, lon: 0 }, { bearing: 90, distanceKm: QUARTER_KM });
    expect(east.lat).toBeCloseTo(0);
    expect(east.lon).toBeCloseTo(90);
  });

  it("wraps the longitude into [-180, 180)", () => {
    expect(destinationPoint({ lat: 0, lon: 170 }, { bearing: 90, distanceKm: QUARTER_KM / 4.5 }).lon).toBeCloseTo(-170);
  });
});

describe("arcAround", () => {
  it("samples points at the radius between the bearings, both ends included", () => {
    const center = { lat: 40, lon: -3 };
    const arc = arcAround(center, { radiusKm: 150, fromDeg: 90, toDeg: 270, samples: 4 });
    expect(arc).toHaveLength(5);
    expect(bearingDeg(center, arc[0]!)).toBeCloseTo(90);
    expect(bearingDeg(center, arc[2]!)).toBeCloseTo(180);
  });

  it("closes a full circle by default", () => {
    const circle = arcAround({ lat: 0, lon: 0 }, { radiusKm: 100 });
    expect(circle).toHaveLength(25);
    expect(circle[24]!.lat).toBeCloseTo(circle[0]!.lat);
    expect(circle[24]!.lon).toBeCloseTo(circle[0]!.lon);
  });
});

describe("breakAtAntimeridian", () => {
  it("inserts a gap where the longitude jumps across 180 degrees", () => {
    const points = [
      { lat: 0, lon: 170 },
      { lat: 1, lon: -175 },
      { lat: 2, lon: -170 },
    ];
    expect(breakAtAntimeridian(points)).toEqual({ lat: [0, null, 1, 2], lon: [170, null, -175, -170] });
  });

  it("keeps continuous lines as they are", () => {
    expect(breakAtAntimeridian([{ lat: 0, lon: 0 }, { lat: 1, lon: 1 }])).toEqual({ lat: [0, 1], lon: [0, 1] });
  });
});
