import type { JsonObject } from "../api/types";

export type JsonKey = string | number;

/** Deep copy of a JSON value (the builder edits a RAM copy, never the reference). */
export function cloneJson<T>(value: T): T {
  return structuredClone(value);
}

export function isObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Value at ``path``, or ``undefined`` when a step is missing. */
export function getIn(value: unknown, path: readonly JsonKey[]): unknown {
  let current = value;
  for (const key of path) {
    if (Array.isArray(current) && typeof key === "number") {
      current = current[key];
    } else if (isObject(current) && typeof key === "string") {
      current = current[key];
    } else {
      return undefined;
    }
  }
  return current;
}

/** Copy of ``value`` with ``path`` set; ``undefined`` deletes an object key. Missing objects are created. */
export function setIn<T>(value: T, path: readonly JsonKey[], next: unknown): T {
  const [key, ...rest] = path;
  if (key === undefined) {
    return next as T;
  }
  if (Array.isArray(value) && typeof key === "number") {
    const copy = [...value];
    copy[key] = setIn(copy[key], rest, next);
    return copy as T;
  }
  const source: JsonObject = isObject(value) ? value : {};
  const child = setIn(source[String(key)], rest, next);
  const copy: JsonObject = { ...source, [String(key)]: child };
  if (child === undefined) {
    delete copy[String(key)];
  }
  return copy as T;
}

/** Copy of ``items`` without the element at ``index``. */
export function removeAt<T>(items: readonly T[], index: number): T[] {
  return items.filter((_, position) => position !== index);
}

/** Copy of ``items`` with ``item`` inserted at ``index``. */
export function insertAt<T>(items: readonly T[], index: number, item: T): T[] {
  return [...items.slice(0, index), item, ...items.slice(index)];
}

/** Array at ``key`` of ``value`` as objects; anything else gives an empty list. */
export function objectList(value: unknown, key: string): JsonObject[] {
  const list = isObject(value) ? value[key] : undefined;
  return Array.isArray(list) ? list.filter(isObject) : [];
}

/** First ``<prefix><n>`` (n from 1) not in ``taken``. */
export function uniqueId(prefix: string, taken: Iterable<string>): string {
  const used = new Set(taken);
  let index = 1;
  while (used.has(`${prefix}${index}`)) {
    index += 1;
  }
  return `${prefix}${index}`;
}
