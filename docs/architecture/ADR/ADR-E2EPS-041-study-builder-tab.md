# ADR-E2EPS-041: Study builder tab

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

Issue #18 asked for a way to prepare a new study (scenario, plan and time base) from a reference one. The user wants to reconfigure carriers, reroute terminals, change asset capabilities (power, spectrum, RF and optical options) and redesign the constellation. The first plan was to edit live inside tab 1, **Scenario and plan**. The user moved this into a separate, leftmost tab, so that tab 1 stays a viewer. The Scenario Generator (#9) is not available yet, so every edit is manual and works on the JSON files the backend already accepts.

## Decision

- A **Study builder** tab, the leftmost one, edits a RAM deep copy (the *draft*) of a reference study. The reference is a bundled example or the study already loaded in the session. The reference files are never changed.
- **Validation:** each edit is posted to `POST /validate` after a 600 ms debounce, and stale answers are dropped. The builder shows the rejections and flags, or the 422 field error (for example a share above 1).
- **Apply** puts the draft into the shared study session (ADR-E2EPS-038) as `builder *.json` files. This clears the previous results; the builder tab stays open. **Download** saves `scenario.json`, `plan.json` and `time_base.json`. **Reset** returns to the reference, and an "edited" marker shows whenever the draft differs from it.
- Sections:
  - **Time base and carriers:** add, remove and rename carriers, with bandwidth, frequency, roll-off and MODCOD table. A rename also updates the plan entries that use the carrier.
  - **Plan entries and routes:**
    - each entry has a carrier and its start and end as offsets in seconds;
    - each terminal has a beam (an existing one or a new one), a share and a demand in Mbps;
    - each terminal path is an ordered node list. The dropdowns offer gateways and user terminals at the ends, and satellites and gateways inside, because hops between two ground nodes are not supported. Every hop has its own transmit power, and a link shared inside an entry gets one power for all routes over it. Inserting or removing a node drops that path's interference deltas, and removing the last route of a beam removes the beam.
  - **Assets:**
    - add RF gateways, optical ground stations and user terminals, and remove them;
    - rename a node, which also updates plan paths and terminals (an id already in use is rejected);
    - change a node's subtype, which switches between RF and optical interfaces and the antenna type;
    - edit RF antenna power, bandwidth, gain and frequency limits, and optical data rate, terminal count and power;
    - copy one satellite's payload to every satellite.
  - **Constellation:**
    - a Walker generator with planes, satellites per plane, altitude, inclination, phasing F and a Star (180°) or Delta (360°) RAAN spread. Its defaults are inferred from the reference constellation. It **replaces every satellite**, gives them ids `sat<plane><slot>` and a template payload, and is capped at 2000 satellites;
    - a per-satellite orbit table where satellites can be added and removed.
  - **Raw JSON:** one editor per file as a fallback for fields without a form. A parse error is shown and the draft is kept.
- The editing logic lives in pure, tested modules in `frontend/src/builder/`. The components in `frontend/src/components/builder/` stay thin. The backend is unchanged.

## Consequences

- Editing does not need a new backend endpoint, and the validator stays the single source of consistency rules. The builder can produce invalid drafts and shows them as such, but it does not block them.
- Tab 1 stays a read-only viewer. Live editing in tab 1 is replaced by Apply.
- The Walker generator rebuilds the satellites, so plan paths through old satellite ids become invalid and the validator reports them. Paths have to be rerouted after a regeneration.
- Rules missing from the demo validator (spectrum, capability, EIRP and PFD, ADR-E2EPS-014) are not enforced in the builder either.
- The Scenario Generator (#9) can later fill the draft instead of a manual edit.
