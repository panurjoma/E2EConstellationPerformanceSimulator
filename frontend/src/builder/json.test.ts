import { describe, expect, it } from "vitest";

import { cloneJson, getIn, insertAt, isObject, objectList, removeAt, setIn, uniqueId } from "./json";

describe("json helpers", () => {
  it("deep-copies a value", () => {
    const value = { a: [{ b: 1 }] };
    const copy = cloneJson(value);
    copy.a[0]!.b = 2;
    expect(value.a[0]!.b).toBe(1);
  });

  it("tells objects from arrays and null", () => {
    expect(isObject({})).toBe(true);
    expect(isObject([])).toBe(false);
    expect(isObject(null)).toBe(false);
  });

  it("reads nested values and gives undefined on a missing step", () => {
    const value = { nodes: [{ id: "a" }] };
    expect(getIn(value, ["nodes", 0, "id"])).toBe("a");
    expect(getIn(value, ["nodes", "x"])).toBeUndefined();
    expect(getIn(value, ["missing", 0])).toBeUndefined();
  });

  it("sets nested values without mutating, creating objects and deleting on undefined", () => {
    const value = { nodes: [{ id: "a", orbit: { raan_deg: 1 } }], keep: true };
    const next = setIn(value, ["nodes", 0, "orbit", "raan_deg"], 5);
    expect(next.nodes[0]!.orbit.raan_deg).toBe(5);
    expect(value.nodes[0]!.orbit.raan_deg).toBe(1);
    expect(next.keep).toBe(true);
    expect(setIn({}, ["a", "b"], 1)).toEqual({ a: { b: 1 } });
    expect(setIn({ a: 1, b: 2 }, ["a"], undefined)).toEqual({ b: 2 });
    expect(setIn({ a: 1 }, [], 3)).toBe(3);
  });

  it("inserts and removes array items by index", () => {
    expect(removeAt([1, 2, 3], 1)).toEqual([1, 3]);
    expect(insertAt([1, 3], 1, 2)).toEqual([1, 2, 3]);
  });

  it("lists the objects under a key", () => {
    expect(objectList({ items: [{ a: 1 }, 2, null] }, "items")).toEqual([{ a: 1 }]);
    expect(objectList({ items: 3 }, "items")).toEqual([]);
    expect(objectList(null, "items")).toEqual([]);
  });

  it("gives the first free numbered id", () => {
    expect(uniqueId("c", ["c1", "c2", "c4"])).toBe("c3");
    expect(uniqueId("b", [])).toBe("b1");
  });
});
