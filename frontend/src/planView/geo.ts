// Spherical helpers for drawing (mean Earth radius); the physics stays in the backend.

export const EARTH_RADIUS_KM = 6371;

export interface LatLon {
  lat: number;
  lon: number;
}

const RADIANS = Math.PI / 180;

/** Initial great-circle bearing from ``from`` to ``to``, degrees clockwise from north in [0, 360). */
export function bearingDeg(from: LatLon, to: LatLon): number {
  const [lat1, lat2] = [from.lat * RADIANS, to.lat * RADIANS];
  const dLon = (to.lon - from.lon) * RADIANS;
  const y = Math.sin(dLon) * Math.cos(lat2);
  const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLon);
  return (Math.atan2(y, x) / RADIANS + 360) % 360;
}

/** Point reached from ``start`` along ``bearing`` (degrees) after ``distanceKm``; longitude in [-180, 180). */
export function destinationPoint(start: LatLon, { bearing, distanceKm }: { bearing: number; distanceKm: number }): LatLon {
  const angle = distanceKm / EARTH_RADIUS_KM;
  const [lat1, lon1, theta] = [start.lat * RADIANS, start.lon * RADIANS, bearing * RADIANS];
  const lat2 = Math.asin(Math.sin(lat1) * Math.cos(angle) + Math.cos(lat1) * Math.sin(angle) * Math.cos(theta));
  const lon2 = lon1 + Math.atan2(Math.sin(theta) * Math.sin(angle) * Math.cos(lat1), Math.cos(angle) - Math.sin(lat1) * Math.sin(lat2));
  return { lat: lat2 / RADIANS, lon: ((((lon2 / RADIANS + 180) % 360) + 360) % 360) - 180 };
}

/** Points at ``radiusKm`` around ``center`` for bearings from ``fromDeg`` to ``toDeg`` inclusive. */
export function arcAround(
  center: LatLon,
  { radiusKm, fromDeg = 0, toDeg = 360, samples = 24 }: { radiusKm: number; fromDeg?: number; toDeg?: number; samples?: number },
): LatLon[] {
  return Array.from({ length: samples + 1 }, (_, index) =>
    destinationPoint(center, { bearing: fromDeg + ((toDeg - fromDeg) * index) / samples, distanceKm: radiusKm }),
  );
}

/** Coordinates for a flat map: a ``null`` gap wherever consecutive longitudes jump across the antimeridian. */
export function breakAtAntimeridian(points: LatLon[]): { lat: (number | null)[]; lon: (number | null)[] } {
  const lat: (number | null)[] = [];
  const lon: (number | null)[] = [];
  points.forEach((point, index) => {
    const previous = points[index - 1];
    if (previous && Math.abs(point.lon - previous.lon) > 180) {
      lat.push(null);
      lon.push(null);
    }
    lat.push(point.lat);
    lon.push(point.lon);
  });
  return { lat, lon };
}
