import { describe, expect, it } from "vitest";

import { NODE_ICONS, nodeElement } from "./nodeElement";

describe("nodeElement", () => {
  it("is the icon of the node kind, centred on the position, with the label as tooltip", () => {
    const image = nodeElement({ id: "sat1", kind: "satellite", subtype: "transparent", lat: 0, lng: 0, altitude: 0.16, label: "sat1 info" }) as HTMLImageElement;
    expect(image.tagName).toBe("IMG");
    expect(image.getAttribute("src")).toBe(NODE_ICONS.satellite.src);
    expect(image.alt).toBe("sat1");
    expect(image.title).toBe("sat1 info");
    expect(image.className).toBe("globe-node globe-node-satellite");
    expect(image.style.width).toBe("22px");
    expect(image.style.transform).toBe("translate(-50%, -50%)");
  });
});
