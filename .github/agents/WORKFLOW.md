# Agent workflow

```mermaid
flowchart TD
    P[Prompt] --> E[constellation-expert]
    E -->|decision made or design artifact changed| D[docs-keeper<br/>ADR, TDD, diagrams, README]
    D --> R
    E -->|self-contained change ready| R[reviewer]
    R -->|problems| E
    R -->|clean| C[Commit]
```

| Agent | Trigger | Output |
|---|---|---|
| `constellation-expert` | Every prompt | Answers, designs, code, draft diagrams, assumptions and questions for Engineering |
| `docs-keeper` | Decision made or design artifact changed | ADR, TDD update, C4/sequence/dynamic-flow diagrams, README |
| `reviewer` | Before every commit | Approval or list of issues |

Commits are created after `reviewer` approval, one per self-contained change. Every implementation commit also updates the handoff file `docs/architecture/TDD/e2eps-implementation-status.md`; `reviewer` rejects an implementation change that leaves it stale.
