# ADR-E2EPS-015: Plan Model, Shared Channels and Seamless Reconfiguration

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

Several carrier signals can share a beam, and terminals sharing a channel contend for it. Which information a terminal demodulates is a network-modelling question. A scenario can offer several constellation designs and beam layouts, so a plan must say which one it uses.

## Decision

- **Plan entry.** A plan is a time-tagged list of assignments. Each entry says, for a time interval, which **beam** (of which design and satellite) each **carrier signal** uses for each **terminal**, plus the gateway and power where relevant.
- **Carrier path in the plan.** Each entry also gives, for the interval, the ordered list of network nodes (ground and space) the carrier uses end to end, for example terminal, satellite, ISL satellites, gateway, core node. The E2EPS evaluates exactly that configuration and does not choose paths. One carrier can serve several terminals: the entry lists the terminal set, the terminals attach at the first hop, and the rest of the path (satellite chain, gateway, core) is shared. An entry may list ordered backup paths; the E2EPS uses the first one whose nodes and links are all available at the step, otherwise the carrier is reported unavailable.
- **Carrier ID and beam overlap.** Each carrier signal has a stable carrier ID. The same carrier ID may be assigned to several overlapping beams at once, to tackle the risk of outage: a terminal is served if at least one of the carrier's beam paths is available at the step. Each beam path has its own node path and allocated power, and the carrier's availability is the OR over its beam paths. This is in addition to the ordered backup paths.
- **Interference in the plan.** An entry may carry an interference delta in dB per step and hop (ADR-E2EPS-017).
- **Multiple designs.** A scenario holds a catalogue of constellation designs and beam layouts. A plan references a design id and beam ids from that catalogue, so different designs and beam options can be compared in Mode A or B.
- **Shared channels.** Several carriers and terminals may share a beam and channel. This is not a constraint violation (it relaxes the carrier-overlap rule in ADR-E2EPS-014). The shared-channel (contention) model decides which signals a terminal demodulates and the resulting capacity per terminal. It sits in the E2EPS Performance Primitives Library; its detail is TBD.
- **Seamless reconfiguration (assumption).** Network reconfiguration between plan intervals is seamless and instantaneous: no handover interruption, switching gap or reconfiguration delay is modelled. Consequently ADR-E2EPS-014 tier 1 does not check slew rate or minimum dwell time.

## Consequences

- Path selection belongs to the Mission Planner (or the engineer in Mode A). The Path Optimisation Library therefore moves out of the E2EPS and is used by the Mission Planner. The E2EPS Path Binder only binds and checks the given paths.
- Mode A plans that are hand-authored must carry paths; the Mission Planner can generate a baseline plan to start from.
- Beam and carrier assignment is explicit per terminal and time, so tier 0 checks can validate capability, payload limits and planned power per assignment.
- Contention changes the interference treatment: same-channel signals on one beam are not counted as interference by default; the shared-channel model owns that.
- Seamless reconfiguration may overestimate performance near beam and satellite changes. It can be revisited by adding a reconfiguration-delay parameter.

## Alternatives Not Selected

- Forbid shared channels: contradicts the contention use case.
- Model handover interruption now: more detail than the challenge needs, and the effect depends on stateful behaviour excluded by ADR-E2EPS-012.

## Traceability

ADR-E2EPS-008, 012, 014; amended 2026-12-13 to carry the carrier path; issue #5.
