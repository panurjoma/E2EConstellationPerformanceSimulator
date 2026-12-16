import { scaled } from "../planView/format";
import type { OrbitalPlane } from "../study/constellation";

export interface ConstellationTableProps {
  planes: OrbitalPlane[];
}

const degrees = (value: number | null) => scaled(value, { factor: 1, unit: "°", digits: 2 });

/** Read-only constellation design of the loaded scenario, one block per orbital plane. */
export function ConstellationTable({ planes }: ConstellationTableProps) {
  if (planes.length === 0) {
    return <p className="muted">The scenario has no satellites.</p>;
  }
  const count = planes.reduce((sum, plane) => sum + plane.satellites.length, 0);
  return (
    <table className="entries constellation">
      <caption>
        {count} satellites in {planes.length} planes
      </caption>
      <thead>
        <tr>
          <th>Satellite</th>
          <th>Altitude</th>
          <th>Inclination</th>
          <th>RAAN</th>
          <th>Arg. of latitude</th>
          <th>Payload</th>
          <th>Interfaces</th>
        </tr>
      </thead>
      {planes.map((plane, index) => (
        <tbody key={String(plane.raanDeg)}>
          <tr className="plane">
            <th colSpan={7}>
              Plane {index + 1} · RAAN {degrees(plane.raanDeg)} · inclination {degrees(plane.inclinationDeg)}
            </th>
          </tr>
          {plane.satellites.map((satellite) => (
            <tr key={satellite.id}>
              <td>{satellite.id}</td>
              <td>{scaled(satellite.altitudeM, { factor: 1e3, unit: "km", digits: 0 })}</td>
              <td>{degrees(satellite.inclinationDeg)}</td>
              <td>{degrees(satellite.raanDeg)}</td>
              <td>{degrees(satellite.argLatitudeDeg)}</td>
              <td>{satellite.payload}</td>
              <td>{satellite.interfaces.join(", ") || "—"}</td>
            </tr>
          ))}
        </tbody>
      ))}
    </table>
  );
}
