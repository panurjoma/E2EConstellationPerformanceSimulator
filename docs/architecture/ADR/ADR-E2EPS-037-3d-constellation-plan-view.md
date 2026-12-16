# ADR-E2EPS-037: 3D constellation plan view, beam types and panel tabs

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

The first plan view (ADR-E2EPS-036) drew nodes and paths as markers and lines on a Plotly orthographic globe, with the small golden study. The user asked for a view that explains the whole constellation:
- satellites shown as small images, with their full orbits;
- a choice between showing every satellite or only those in use at the step;
- the beam types made visible: RF beams spread to a footprint, while an optical laser is a single line, and inter-satellite links (ISLs) are optical only;
- a larger example study;
- panel tabs for the communication type of each hop (RF or optical) and for the constellation design.

Plotly's geo globe cannot place HTML images at altitude or draw 3D orbits, and its orthographic projection flattens the satellites onto the surface.

Live editing of the study comes next (implementation status, item 8c), so the view must stay driven by the `/plan-view` response.

## Decision

- **3D globe:** `globe.gl` 2.46 (three.js), wrapped in a thin `Globe3D` component. It is the default View; the Plotly flat map stays as the second option. This replaces the Plotly orthographic globe of ADR-E2EPS-036.
  - Nodes are HTML elements with bundled SVG icons (satellite, gateway, terminal), placed at their altitude.
  - The Earth texture is NASA Blue Marble (public domain), bundled in `frontend/public/textures/`, so the 3D globe works offline.
  - The camera starts over the ground-node centre at altitude 1.4 Earth radii.
- **Orbit rings from the backend:** `/plan-view` adds an `orbit` to each satellite track. The ring covers one orbital period of the circular orbit, with 120 samples, and is frozen in the Earth-fixed frame at the run epoch (GMST). The orbit radius matches the position provider. The ring therefore shows the orbit plane, not the ground track. A **Show orbits** toggle hides the rings.
- **Hop descriptors from the backend:** each path in `/plan-view` carries `hops`, one per consecutive node pair: link class, technology (`rf` or `optical`), the interface at each end with its antenna type, and the RF band or the optical wavelength and data rate. When a hop cannot be resolved, it carries an `error` instead. The frontend does not infer link types.
- **Beam rendering**, in both views:
  - **RF hop:** a spread beam, shown as 12 rays from the satellite to a 150 km footprint ring around the ground end. The footprint size is illustrative, not the antenna's real beamwidth.
  - **Optical hop**, ISLs included: a single solid laser line. On the 3D globe it is 3 px wide (three-globe takes `pathStroke` in pixels).
  - **Backup paths:** dashed, as before. Primary paths are solid. Colours stay one per carrier.
- **Satellites filter:** **All satellites** (default) or **In use at this step**, which keeps only the satellites on the primary or backup paths of the entries active at the step. The filter applies to icons and orbit rings.
- **Flat map:** it now draws RF wedges and optical lines with the same rules, and zooms to fit the ground nodes only (satellites span the globe).
- **Panel tabs:**
  - **Carrier:** the configuration and plan entries, as before.
  - **Links:** one row per hop of every scheduled path: entry, carrier, terminal, path, hop, link class, technology, spectrum and both interfaces. Rows active at the step are highlighted.
  - **Constellation:** read-only. Satellites are grouped by orbital plane (same inclination and RAAN), with their orbit elements and payload.
- **Examples:** an **Example** selector loads one of two studies bundled in `frontend/public/examples/`:
  - **Constellation** (default):
    - 4 planes of 6 satellites, at 1050 km and 89° inclination;
    - 2 RF gateways and 1 optical ground station;
    - 6 terminals;
    - 4 carriers, one of them using an optical feeder and an ISL;
    - a 10-minute window.
    - The plan must validate; `tests/test_examples.py` checks this.
  - **Basic:** the golden study.
- **Code structure:** pure modules, each with tests:
  - `planView/geo.ts`: great-circle geometry;
  - `planView/hops.ts`: per-hop beam geometry;
  - `planView/scene3d.ts`: globe.gl data;
  - `planView/links.ts`: Links rows;
  - `planView/nodeElement.ts`: icons;
  - `study/constellation.ts`: plane grouping.
  - `globe.gl` is replaced by a recording fake in the Vitest setup, because jsdom has no WebGL.
- **Bundle:** Vite `manualChunks` splits `plotly` and `globe` (three.js and globe.gl) into vendor chunks.

## Consequences

- The constellation geometry and beam types can be read at a glance, and the 3D globe needs no internet. The flat map still loads its coastlines from the Plotly CDN.
- The `/plan-view` response grows by one ring of 121 points per satellite and the hop descriptors, which is small for the demo sizes.
- Orbit rings are frozen at the epoch, so they drift from the moving ground track over a long window. This is acceptable for a view of the orbit planes.
- The footprint and ray count are visual conventions, not link-budget outputs.
- WebGL rendering is not unit-tested (it is faked in jsdom); a live check in a browser covers it.
- The bundle grows by about 2 MB (three.js), in its own chunk.

## Alternatives Not Selected

- **Keep the Plotly orthographic globe:** it has no altitude, no images and no 3D orbits.
- **CesiumJS:** a full virtual globe with time animation, but heavier, with its own asset pipeline and token-based imagery by default.
- **Raw three.js:** more code for the same result; globe.gl already provides points, HTML elements and paths on a globe.
- **Infer link types in the frontend:** it would duplicate the scenario rules. The backend already resolves the interfaces.
- **Real beam footprints from the antenna patterns:** they belong to the link budget, not the plan view, and are not needed for the demo.

## Traceability

Partly supersedes ADR-E2EPS-036 (the Plotly orthographic globe). Related to ADR-E2EPS-020, 032 and 035. Issue #18 (PR 2). TDD sections 3 and 4 and the implementation status.
