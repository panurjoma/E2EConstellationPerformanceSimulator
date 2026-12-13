### Summary

<!-- Short summary of changes (required) -->

### Work Item / Requirement

<!-- Link to the work item, demand or challenge requirement (required) -->

### Testing Questions

**What was added/changed?**

**Why was it added/changed?**

**How was it tested, and what else could be tested?**

**Any additional information that will assist in testing?**

### Quality

- [ ] `make e2eps-check` passes (ruff, mypy, tests with coverage >= 80%)
- [ ] Private (`_`-prefixed) functions have tests

### Documentation

If the architecture or a decision changed, verify the following was updated:
- [ ] ADR (`docs/architecture/ADR`) and ADR index
- [ ] TDD (`docs/architecture/TDD/e2eps-tdd.md`)
- [ ] arc42 / ICD, if applicable
- [ ] C4 diagram(s) in `docs/diagrams` (`make c4-validate` passes)
- [ ] README
