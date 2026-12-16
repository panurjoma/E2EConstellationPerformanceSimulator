import gatewayIcon from "../assets/gateway.svg";
import satelliteIcon from "../assets/satellite.svg";
import terminalIcon from "../assets/terminal.svg";
import type { GlobeNode } from "./scene3d";

export const NODE_ICONS: Record<GlobeNode["kind"], { src: string; size: number }> = {
  satellite: { src: satelliteIcon, size: 22 },
  gateway: { src: gatewayIcon, size: 18 },
  user_terminal: { src: terminalIcon, size: 14 },
};

/** Marker of a node: its icon, centred on the position, with the label as tooltip. */
export function nodeElement(node: GlobeNode): HTMLElement {
  const { src, size } = NODE_ICONS[node.kind];
  const image = document.createElement("img");
  image.src = src;
  image.alt = node.id;
  image.title = node.label;
  image.className = `globe-node globe-node-${node.kind}`;
  image.style.width = `${size}px`;
  image.style.height = `${size}px`;
  image.style.transform = "translate(-50%, -50%)";
  return image;
}

