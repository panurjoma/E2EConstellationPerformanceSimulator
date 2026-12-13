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
- **Multiple designs.** A scenario holds a catalogue of constellation designs and beam layouts. A plan references a design id and beam ids from that catalogue, so different designs and beam options can be compared in Mode A or B.
- **Shared channels.** Several carriers and terminals may share a beam and channel. This is not a constraint violation (it relaxes the carrier-overlap rule in ADR-E2EPS-014). The shared-channel (contention) model decides which signals a terminal demodulates and the resulting capacity per terminal. It sits in the E2EPS Performance Primitives Library; its detail is TBD.
- **Seamless reconfiguration (assumption).** Network reconfiguration between plan intervals is seamless and instantaneous: no handover interruption, switching gap or reconfiguration delay is modelled. Consequently ADR-E2EPS-014 tier 1 does not check slew rate or minimum dwell time.

## Consequences

- Beam and carrier assignment is explicit per terminal and time, so tier 0 checks can validate capability, payload limits and planned power per assignment.
- Contention changes the interference treatment: same-channel signals on one beam are not counted as interference by default; the shared-channel model owns that.
- Seamless reconfiguration may overestimate performance near beam and satellite changes. It can be revisited by adding a reconfiguration-delay parameter.

## Alternatives Not Selected

- Forbid shared channels: contradicts the contention use case.
- Model handover interruption now: more detail than the challenge needs, and the effect depends on stateful behaviour excluded by ADR-E2EPS-012.

## Traceability

ADR-E2EPS-008, 012, 014; issue #5.
