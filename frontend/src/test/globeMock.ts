// Stand-in for globe.gl (three.js needs WebGL, which jsdom lacks): every method is chainable and recorded.

export interface FakeGlobeRecord {
  element: HTMLElement;
  calls: [string, unknown[]][];
}

export const globeInstances: FakeGlobeRecord[] = [];

export function FakeGlobe(element: HTMLElement): object {
  const record: FakeGlobeRecord = { element, calls: [] };
  globeInstances.push(record);
  const proxy: object = new Proxy(
    {},
    {
      get:
        (_, name) =>
        (...args: unknown[]) => {
          record.calls.push([String(name), args]);
          return proxy;
        },
    },
  );
  return proxy;
}

/** Arguments of the last call of ``method`` on ``record``. */
export function lastCall(record: FakeGlobeRecord, method: string): unknown[] | undefined {
  return record.calls.filter(([name]) => name === method).at(-1)?.[1];
}
