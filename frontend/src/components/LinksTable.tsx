import type { LinkRow } from "../planView/links";

export interface LinksTableProps {
  rows: LinkRow[];
  activeEntryIndices: Set<number>;
}

/** Hops of the paths with their link class and communication technology (RF band or optical wavelength). */
export function LinksTable({ rows, activeEntryIndices }: LinksTableProps) {
  if (rows.length === 0) {
    return <p className="muted">No paths scheduled. Show the plan view to list the links.</p>;
  }
  return (
    <table className="entries links">
      <caption>Links per hop (highlighted rows are active at this step)</caption>
      <thead>
        <tr>
          <th>Entry</th>
          <th>Carrier</th>
          <th>Terminal</th>
          <th>Path</th>
          <th>Hop</th>
          <th>Link class</th>
          <th>Comm</th>
          <th>Band / wavelength</th>
          <th>Tx interface</th>
          <th>Rx interface</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row, index) => (
          <tr key={index} className={activeEntryIndices.has(row.entryIndex) ? "active" : undefined}>
            <td>{row.entryIndex}</td>
            <td>{row.carrierId}</td>
            <td>{row.terminalId}</td>
            <td>
              {row.beamId} {row.role}
            </td>
            <td>{row.hop}</td>
            <td>{row.linkClass}</td>
            <td className={`tech tech-${row.technology.toLowerCase()}`}>{row.technology}</td>
            <td>{row.spectrum}</td>
            <td>{row.txInterface}</td>
            <td>{row.rxInterface}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
