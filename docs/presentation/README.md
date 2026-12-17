# Challenge Presentation

[`e2eps-digital-twin-2026.html`](e2eps-digital-twin-2026.html) is the Digital Twin 2026 challenge presentation. It is
one self-contained, unbranded HTML file (ADR-E2EPS-047): open it in a browser, with no server or network needed.

- Navigate with the arrow keys, the chapter list or the story map. Click a diagram to zoom it.
- "Requirements and decisions" on each scene shows its business coverage, design benefit and trace to ADRs.
- "Review decisions" on the closing scene lists the open decisions and limitations.

## Content

It has eight chapters:

1. problem and scope;
2. the Digital Twin solution;
3. the E2EPS architecture (C4 and SysML);
4. workflow and data;
5. implemented modules, their I/O and the demo;
6. implementation setup and deployment;
7. development setup and AI workflow;
8. assumptions, limitations, questions for Engineering and future improvements.

## Rebuilding

The deck is built with an internal presenter tool (`ses-design-presentation`) as the manual pack
`e2eps-digital-twin-2026`, which lives in that tool. Run the steps in this repository unless noted:

1. Export the diagrams with `make c4-export` and `make sysml-build`.
2. Copy the PNGs into the pack's `assets/`, downscale them to at most 3200 px, pad any image narrower than 1.8:1 at the sides and palette-quantise them.
3. In the presenter tool, run these with `DEMAND=e2eps-digital-twin-2026`:
   - `npm run sync:manual`;
   - `npm run validate -- --live`;
   - `npm run export`, with the `brandLogo` setting left out of `sources.local.json`, so no logo is embedded;
   - `node .local/cards/debrand.mjs dist/e2eps-digital-twin-2026.html`, which swaps the tool's font and palette for system fonts and a neutral navy and teal palette;
   - `npm run test:browser`. Its export step rewrites the HTML, so run `debrand.mjs` again afterwards.
4. Copy `dist/e2eps-digital-twin-2026.html` here.
