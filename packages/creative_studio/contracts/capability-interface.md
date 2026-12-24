# Capability interface — Creative Studio V1

Every engine/service plugs in through one declaration
(`capability-manifest.schema.json`, live entries in
`../registries/capabilities.json`). The selector routes scenes; a
capability executes one scene contract; independent QA judges the frozen
result. No capability may grade its own output as publishable.

## Inputs

- A **scene contract** (`scene-contract.schema.json`): purpose, duration,
  routed `capability` + fallback, selector tags, typed `inputs`, `caps`,
  disclosure, rights, QA checklist, known failure modes.
- Only assets named in the contract / asset registry, with provenance.
  Unregistered assets entering after render are a process failure.
- Format-pack identity rules (documentary ≠ Youssef; identities never merge).

## Outputs

- The artefact named in `outputs` (plate+sidecar, GLB+previews, clip,
  narration+captions, frozen MP4+SHA-256, QA verdict…), plus:
  config/seed/prompt needed to reproduce or honestly labelled
  "re-promptable, not reproducible", native-vs-upscale label, credits.
- A result record: status, measured facts only (exit codes, durations,
  hashes), failure reason if any. Never fake activity or progress.

## Caps (hard limits, asserted not aspirational)

Caps live in the manifest and, where code exists, in code (e.g. motionkit
≤5–6s plate motion; diagram ≤7% / ≤3s; dive ≤1.50×; one speaker/short
line; hero frame before character scaling). Exceeding a cap requires a
new benchmark + independent QA + owner gate — not a config tweak.

## Dimensional status (v1.1)

`status` is a backward-compatible rollup; `status_dimensions` is the
scoped truth: `engineering_capability`, `preview_validation`,
`asset_quality`, `rendering_capacity`, `rights_readiness`,
`production_readiness` — each `{level, scope, evidence, exceptions[]}`.
Levels: `operational | preview | conditional | consolidation | cleared |
unverified | not-ready | fail | blocked | proposal | not-applicable |
unknown`. Rules:

- Whole-capability `blocked` only when no usable engineering/preview
  dimension exists. A failed hero/asset/sub-route (EP004 hero, native
  AI video, 1080p Cycles route, publish action) is a scoped
  dimension/exception — the rest of the engine stays available.
- A proof/benchmark/manifest declares in its own `status_dimensions`
  which dimension(s) it claims to validate; it does not upgrade the
  registry. Registry changes need independent QA evidence.
- `production_readiness` `blocked|fail|not-ready` on a routed capability
  forbids a `publishable|published` manifest (kernel-enforced).
- Field is optional in schemas (old manifests validate); live registry
  entries must carry all six dimensions (test-enforced).

## Rights

`rights.status`: `cleared | conditional | unverified | blocked |
not-applicable`, with licence/credits notes. Output publishability
inherits the worst input status. Internal QA PASS ≠ publishable
(fog-water v2: 7.9/8.0 internal, FAIL publishable, rights 3.5/10).
Rights ledger is completed **before** render; R1 plates / R2 voice /
R3 music / R4 upload package are the standing P0s.

## QA

- Independent visual (09) ∥ technical (10) on frozen, hashed artefacts;
  critical defects block; ≤3 cycles per gate; owner gate only on
  both-QA PASS or written waiver.
- Metrics (qa_runner, frame-diff, loudnorm) are diagnostics, never
  artistic approval; builder scores are distrusted.
- 390px legibility, disclosure exactly once per illustrated shot,
  per-plate fact gate, distinct faces, owner eye/ear final.

## Failure behaviour

Fail closed and labelled, **scoped to the failing dimension/route**:
`blocked` (rights/region/owner decision for that route), `FAIL` (QA for
that asset/proof), or error with measured detail. A scoped failure never
relabels the whole engine blocked while usable dimensions remain. Closed routes stay closed
without materially different approach + owner approval: procedural CGI
liquid/foam, animated-PowerPoint, flattened-image warp as animation,
manual external video queues, owner filming/props delegation,
retrying native AI video while region-blocked. A failed capability
returns its fallback route from the selector — it never silently
substitutes a weaker method and calls it the same thing.
