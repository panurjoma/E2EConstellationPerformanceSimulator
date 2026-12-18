# Copilot Session Report

The usage figures come from the Copilot CLI session store on the developer machine
(`assistant_usage_events` and `turns`). The challenge was built in one GitHub Copilot CLI session (CLI 1.0.128),
resumed across days. Older history was compacted into checkpoints, and the repository handoff file
(`docs/architecture/TDD/e2eps-implementation-status.md`) carried the state between days. Figures were taken on
2026-12-18 at 09:20 UTC, before this final submission step, which adds a few more calls. The prompts themselves are in
the [prompt log](prompt-log.md), and the way of working is described in [README.md](README.md).

## 1. Summary

| Item | Value |
|---|---|
| Session | One Copilot CLI session, 2026-12-13 to 2026-12-18 |
| Developer prompts | 127 user turns (the prompt log keeps 72 prompts verbatim; the rest are short steering turns) |
| Model calls | 2,253 (2,187 by the main agent, 66 by subagents) |
| Input tokens | 259.9 M, of which 252.6 M (97.2%) were cache reads |
| Cache writes | 7.3 M tokens |
| Output tokens | 2.18 M (including 0.39 M reasoning tokens) |
| AI credits | 12,899 |
| Models | claude-sonnet-5.5 (2026-12-13 to 14), then claude-opus-5.5 (2026-12-14 to 18) |

## 2. By Model and Agent

| Model | Agent | Calls | Input tokens | Cache read | Output tokens | AI credits |
|---|---|---|---|---|---|---|
| claude-opus-5.5 | main | 1,841 | 216.6 M | 210.9 M | 1.83 M | 11,466 |
| claude-sonnet-5.5 | main | 346 | 36.8 M | 35.6 M | 0.31 M | 1,063 |
| claude-opus-5.5 | subagents | 63 | 6.4 M | 6.1 M | 0.05 M | 357 |
| claude-sonnet-5.5 | subagents | 3 | 0.1 M | 0.07 M | 0.002 M | 13 |

## 3. By Day

| Day | Prompts | Input tokens | Output tokens | AI credits | Main work |
|---|---|---|---|---|---|
| 2026-12-13 | 52 | 27.7 M | 0.23 M | 777 | Agent harness, standards, CI, Digital Twin and E2EPS design (#1, #3, #5) |
| 2026-12-14 | 11 | 13.0 M | 0.13 M | 539 | Performance library and evaluator (#7, #12) |
| 2026-12-15 | 10 | 13.7 M | 0.17 M | 973 | Core pipeline from plan to KPIs (#14) |
| 2026-12-16 | 22 | 79.4 M | 0.73 M | 4,386 | Constraint validator, demo API and frontend (#16, #18) |
| 2026-12-17 | 28 | 110.4 M | 0.81 M | 5,276 | Scenario assistant, architecture refresh, SysML, presentation (#25, #24) |
| 2026-12-18 | 4 | 15.9 M | 0.12 M | 952 | Delivery package, customer demand module, cloud providers, this report (#24, #30) |

## 4. Reading the Numbers

- Input tokens are dominated by the context resent on every call: instructions, the conversation and file reads.
  Prompt caching served 97% of them, so new input was about 7 M tokens.
- Two days (2026-12-16 and 17) used 75% of the credits. The frontend and the browser tests needed many short
  edit-and-verify loops, and the presentation pipeline needed many export and visual checks.
- Subagents used under 3% of the credits. They were kept for independent reviews and broad searches, and simple reads
  were done directly.
- The token-saving measures are described in [README.md, section 7](README.md#7-saving-tokens-and-time):
  - the handoff file instead of long recaps;
  - targeted reads;
  - one PR at a time;
  - make targets that print only failures.

## 5. Outcome

- 17 pull requests merged, with only one open at a time.
- 14 issues: 11 completed and 3 closed as not planned.
- 52 ADRs.
- Every commit after the initial GitHub commit carries the `Co-authored-by: Copilot` trailer.
- The full history is in the repository: https://github.com/panurjoma/E2EConstellationPerformanceSimulator
