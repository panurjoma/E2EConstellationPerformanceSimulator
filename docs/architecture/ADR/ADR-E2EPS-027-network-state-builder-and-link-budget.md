# ADR-E2EPS-027: Network State Builder and Link Budget

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 4 turns plan paths, the scenario catalogue (ADR-E2EPS-025) and node positions (ADR-E2EPS-026) into the per-hop radio state the Evaluator consumes (`PathInputs`). The scenario describes RF receivers by G/T only, power budgets per antenna, and optical terminals by a power budget against receiver sensitivity. These choices were agreed with the user.

## Decision

- **Pure link-budget module** (`src/e2eps/link/budget.py`): free-space loss, phased-array scan loss, power scale, EIRP, `C/T`, noise, fixed C/I interference and received optical power, as numpy functions of primitives.
- **RF hops.**
  - Received carrier: `C/T = EIRP - FSL(f_c, d) - rain - atmospheric - rx scan loss + G/T`, where EIRP is `P_tx * scale + G_tx - tx scan loss`.
  - Noise: `N/T = k * Rs`, with the symbol rate `Rs = bandwidth / (1 + roll-off)`. `bandwidth_hz` is the occupied bandwidth, so `C/N` is Es/N0, which matches the DVB-S2X thresholds.
  - Powers are referred to the receiver's system noise temperature (W/K). The SINR is exact, and any interference must be given in the same units.
  - Fixed C/I per link class adds `I = C / (C/I)`. Computed interference (item 5) is added through `interference_w`.
  - **Scan.** Phased arrays lose `10 k log10(cos θ)` at the off-axis angle from their boresight (zenith on the ground, nadir in space), at both ends. Beyond `max_scan_deg` the hop is down. Dishes track without loss.
- **Power budget.** Each RF transmitting interface (a node's user antenna or its feeder antenna) sums the power its primary-path links allocate to carriers at each step (`rf_power_w`). When the sum exceeds the antenna's `power_budget_w`, every carrier on that interface is scaled by `budget / total`. A backup path counts its own power if its interface allocates less on primary paths.
- **Optical hops.** Received power `= P_tx + G_tx + G_rx - FSL(λ, d) - tx and rx pointing loss - atmospheric loss`.
  - The hop is up when it has line of sight, is within both terminals' maximum range, and meets the receiver's sensitivity.
  - It carries no SINR: carrier `inf` and noise 0, so its segment never limits the MODCOD. A technology change always regenerates, so optical hops never share a segment with RF hops.
  - Its data rate (the lower of both terminals') caps the path capacity through the new `PathInputs.capacity_cap_bps`.
- **Hop availability.** `hop_up` needs line of sight (ADR-E2EPS-026), elevation at or above the ground node's `min_elevation_deg`, the scan limit for RF hops, and the optical budget for optical hops.
- **Other path inputs.**
  - `regenerates_after` comes from `regeneration_mask_for` (regenerative payload or technology change).
  - `processing_s` is the processing delay of the node at the end of each hop.
  - `node_loss` comes from the scenario.
  - `offered_bps` is the terminal's demand.
  - The ISL grazing altitude is the scenario field `isl_grazing_altitude_m` (default 0 m).
- **Not modelled:** RF pointing loss, Doppler, sharing an optical link's rate between carriers (ADR-E2EPS-016), and the plan interference delta, which belongs to item 5.

## Alternatives Not Selected

- **Separate receive gain and noise temperature:** more catalogue fields for no change in SINR.
- **Noise over the occupied bandwidth:** about 0.4 dB pessimistic at roll-off 0.1, and inconsistent with Es/N0 thresholds.
- **Rejecting over-budget steps:** stricter, but it loses results. The Constraint Validator (tier 2) will report them.
- **Power budget per node:** a satellite's user and feeder antennas have separate amplifiers and budgets in the catalogue.
- **An equivalent SINR for optical hops through MODCOD:** optical terminals are specified by data rate and sensitivity, not MODCOD.

## Consequences

- Item 5 must compute interference in the same `C/T` units at the victim receiver (interfering EIRP minus losses plus the victim's G/T).
- The end-to-end entry point (item 7) calls `rf_power_w` once per run and `build_entry_inputs` per entry. `schedule_plan`'s `regenerative_nodes` argument is no longer needed by the builder.

## Traceability

Related to ADR-E2EPS-016, 017, 022, 023, 024, 025 and 026. Issue #14, item 4.
