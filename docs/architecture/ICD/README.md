# Interface Control Documents

An ICD is the single source of truth for an interface crossing a system boundary (for example with other Digital Twin components or Engineering teams' data). TDDs reference the ICD and never redefine the contract.

Follow the `arc-architecture/icd` conventions: one folder per interface named after the context and external system, containing:

```
<interface>/
├── README.md     # summary and details
├── ICD.md        # contract description, versioning
├── http/         # OpenAPI schema (API-first)
└── <transport>/  # other schemas (files, messages)
```

Every schema carries a version; changes go through a reviewed PR.

No interfaces defined yet.
