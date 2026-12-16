# ADR-E2EPS-025: Scenario Catalogue, Node Subtypes and Link Technology per Hop

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 2 needs a minimal scenario catalogue. The design allows RF, optical and laser links behind a link-type interface (ADR-E2EPS-005, 009), but the Evaluator treated every hop as RF, with antenna gains and SINR. Nothing said which hops are optical, or what happens when a signal enters a node over RF and leaves it over optical. These choices were agreed with the user. Rivada 600 publicly describes Ka-band user and feeder links, optical inter-satellite links and on-board processing.

## Decision

- **Node kinds and subtypes** (pydantic, `src/e2eps/scenario/models.py`):
  - **User terminal:** `fixed_dish` (dish antenna), `fixed_phased_array` (phased array), or `maritime_mobile` (either antenna, with a constant speed and heading from the epoch position).
  - **Gateway:** `rf_gateway` (RF antenna only) or `optical_ground_station` (optical terminal only).
  - **Satellite:** a circular orbit, a payload type (`transparent` or `regenerative`), and up to three interfaces: a user phased array, an RF feeder antenna, and an optical terminal used for ISLs and optical feeder links.
  - **Every node:** `loss_rate` (ADR-E2EPS-024) and `processing_delay_s`. Ground nodes have a minimum elevation.
- **Interfaces.**
  - An **RF antenna** has a type (dish or phased array), band, transmit gain (dBi), G/T (dB/K) and power budget (W). A phased array also has a scan-loss exponent `k` (default 1.2) and a maximum scan angle (default 60 degrees). Its gain is `G0 + 10 k log10(cos θ)`; a dish has no scan loss.
  - An **optical terminal** has a wavelength, data rate, maximum range, transmit power, transmit and receive gains, pointing loss, receiver sensitivity, and a number of simultaneous links.
- **Link class and technology per hop.** The kinds of a hop's two nodes set its class, and the class sets the technology and the interfaces used:

  | Class | Technology | Interfaces used |
  |---|---|---|
  | `user_uplink`, `user_downlink` | RF | terminal antenna and satellite user array |
  | `feeder_uplink`, `feeder_downlink` | RF | RF gateway antenna and satellite feeder antenna |
  | `optical_feeder_uplink`, `optical_feeder_downlink` | Optical | optical ground station and satellite optical terminal |
  | `isl` | Optical | satellite optical terminals |

  Hops between two ground nodes are out of scope. A hop whose node lacks the interface is rejected.
- **A technology change forces regeneration.** A node where the signal arrives over one technology and leaves over the other demodulates and remodulates it. The path therefore splits into independent segments there (ADR-E2EPS-017), and no antenna gain or RF SINR crosses an optical hop. `regeneration_mask_for` marks a hop as regenerating when its end node is a regenerative satellite or the technology changes there.
- **Optical hop model (item 4).** Received power = `Pt + Gt + Gr - FSL(λ, d) - pointing loss - atmospheric loss`, where the atmospheric loss applies to optical feeder links. The hop is up when line of sight holds, the distance is within the maximum range, and the received power is at or above the receiver sensitivity. Its data rate caps the carrier's capacity, as a bottleneck segment. Sharing an optical link's rate between carriers stays out of scope (ADR-E2EPS-016).
- **RF carriers only.** The plan schedules RF carriers: centre frequency, bandwidth, roll-off, MODCOD table reference, implementation loss and packet size. Optical hops are transport, not carriers.
- **Fixed impairments per link class.** Each class can have a rain loss (dB), an atmospheric loss (dB) and, for RF classes only, a fixed C/I (dB). The losses reduce the received power; the C/I adds `C / (C/I)` to N+I, together with any interference the Interference Evaluator computes and the plan delta. A class that is not listed has no impairment.
- **Adaptor** (`src/e2eps/scenario/adaptor.py`): pure functions that resolve a hop's class, technology and interfaces, plus per-path regeneration, impairment loss, node loss, and `LinkSettings` for a carrier.

## Alternatives Not Selected

- **Transparent RF-over-optical** (analogue RF on a laser carrier): rare in practice, and it would need cascaded RF and optical noise models.
- **Ideal optical hops** (gated only by line of sight and range): it ignores pointing and atmospheric effects, which matter for optical ground stations.
- **Optical hops that do not cap capacity:** simpler, but it hides an obvious bottleneck.
- **A generic list of interfaces per node, with a role on each:** more flexible, but harder to validate. Typed fields per node kind are enough for the subtypes chosen.
- **Interference as a plain dB degradation:** it does not compose with computed interference.
- **More terminal subtypes** (aero mobile, IoT or handheld): left for later.

## Consequences

- The Network State Builder (item 4) applies the RF budget (with scan loss for phased arrays), the optical budget, the impairments and the C/I. The Evaluator must treat optical segments as capped at the data rate, outside the MODCOD selection.
- The position provider (item 3) moves maritime terminals along their heading.
- The Constraint Validator (tier 0) will check bands, interface counts and catalogue references later.

## Traceability

Related to ADR-E2EPS-005, 009, 014, 016, 017, 022 and 024. Issue #14, item 2.
