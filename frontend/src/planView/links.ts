import type { InterfaceView, PlanView } from "../api/types";
import { hopTechnology, nodeKinds } from "./hops";

export interface LinkRow {
  entryIndex: number;
  carrierId: string;
  terminalId: string;
  beamId: string;
  role: string;
  hop: string;
  linkClass: string;
  technology: string;
  /** Band (RF) or wavelength (optical) of the transmit interface. */
  spectrum: string;
  txInterface: string;
  rxInterface: string;
}

export function interfaceLabel(view: InterfaceView | null | undefined): string {
  if (!view) {
    return "—";
  }
  return view.antenna_type ? `${view.port} (${view.antenna_type})` : view.port;
}

export function spectrumLabel(view: InterfaceView | null | undefined): string {
  if (!view) {
    return "—";
  }
  if (view.technology === "optical") {
    const rate = view.data_rate_bps ? `, ${view.data_rate_bps / 1e9} Gbps` : "";
    return view.wavelength_nm ? `${view.wavelength_nm} nm${rate}` : "optical";
  }
  return view.band ?? "RF";
}

/** One row per hop of every path of the entries of ``carrierId`` (all carriers when ``null``), in plan order. */
export function linkRows(view: PlanView, { carrierId }: { carrierId: string | null }): LinkRow[] {
  const kinds = nodeKinds(view);
  return view.entries
    .filter((entry) => carrierId === null || entry.carrier_id === carrierId)
    .flatMap((entry) =>
      entry.terminals.flatMap((terminal) =>
        terminal.paths.flatMap((path) =>
          path.nodes.slice(1).map((rx, index) => {
            const hop = path.hops?.[index];
            const technology = hopTechnology(path, index, kinds);
            return {
              entryIndex: entry.entry_index,
              carrierId: entry.carrier_id,
              terminalId: terminal.terminal_id,
              beamId: path.beam_id,
              role: path.rank === 0 ? "primary" : `backup ${path.rank}`,
              hop: `${path.nodes[index] as string} → ${rx}`,
              linkClass: hop?.error ?? hop?.link_class ?? "—",
              technology: technology === "rf" ? "RF" : "Optical",
              spectrum: spectrumLabel(hop?.tx_interface),
              txInterface: interfaceLabel(hop?.tx_interface),
              rxInterface: interfaceLabel(hop?.rx_interface),
            };
          }),
        ),
      ),
    );
}
