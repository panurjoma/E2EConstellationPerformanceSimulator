# ADR-E2EPS-026: Position Provider: WGS-84, Unperturbed Circular Orbits and Dead Reckoning

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 3 needs node positions and per-hop geometry at each step so the link budget (item 4) can compute distance, elevation, scan angle and line of sight. The Orbit Model service is not available yet, and it is still open whether it will be reached over gRPC or in process. The user chose the WGS-84 ellipsoid with no orbit perturbations.

## Decision

- **Interface.** `PositionProvider` is a callable `(node_ids, *, offsets_s) -> NodeStates`, where `offsets_s` are the step offsets in seconds from the scenario epoch. `NodeStates` holds ECEF positions and unit boresights of shape (steps, nodes, 3) and an `is_ground` mask. The Orbit Model can replace the in-process implementation without changing its callers.
- **Earth model.** WGS-84 ellipsoid (a = 6 378 137 m, f = 1/298.257223563). Ground nodes are converted from geodetic latitude, longitude and altitude to ECEF.
- **Satellites.** Circular Keplerian orbits with no perturbations (no J2, drag or third bodies). The radius is a plus the altitude, the mean motion is `sqrt(GM / r^3)`, and RAAN and argument of latitude are inertial at the epoch. ECI is rotated to ECEF by the Earth rotation angle, GMST at the epoch (IAU 1982 linear form, UT1 taken as UTC) plus the sidereal rate times the offset. Polar motion, precession and nutation are ignored.
- **Maritime terminals.** Dead reckoning along a rhumb line at constant speed and heading: latitude advances with the meridian radius, longitude with the prime-vertical radius at the mid latitude. Latitude is clipped at 89.9 degrees.
- **Boresights.** Ground nodes point to the geodetic zenith (ellipsoid normal). Satellites point to geocentric nadir. Off-axis angles from these boresights are the phased-array scan angles used in item 4.
- **Hop geometry** (`path_geometry`): per step and hop, distance, elevation seen from the ground end (NaN between satellites), transmit and receive off-axis angles, and line of sight.
  - A hop with a ground end has line of sight when the elevation is at least 0. The node's minimum elevation is applied in item 4, where it sets `hop_up`.
  - A hop between satellites has line of sight when the segment clears the ellipsoid raised by a grazing altitude (default 0 m), checked exactly by scaling the ellipsoid to a unit sphere.

## Alternatives Not Selected

- **Spherical Earth:** simpler, but up to about 21 km error in radius and a different local zenith, which bias elevation at low angles.
- **SGP4 or J2 propagation:** more accurate over days, but it needs TLEs or more orbit fields. The Orbit Model will own that.
- **Great-circle motion for terminals:** marginally more accurate; constant heading matches how a vessel's course is usually given.
- **Calling the Orbit Model now:** its integration is undecided, so the provider interface keeps the choice open.

## Consequences

- The geometry modules (`src/e2eps/geometry/`) are pure numpy and reusable by the Constraint Validator (tier 1) and the frontend replay.
- Satellite positions drift from reality over long runs because perturbations are ignored; acceptable for scenario-scale studies.
- Item 4 consumes `HopGeometry` for FSPL, scan loss, minimum elevation and optical range.

## Traceability

Related to ADR-E2EPS-016 and 025. Issue #14, item 3.
