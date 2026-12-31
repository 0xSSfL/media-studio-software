# creative_studio

Creative-studio kernel, contracts, example registries, documentary-graphics
production template, and reusable Yusuf character specs. Extracted
2026-12-24 under the owner-approved Repo B (`media-studio-software`)
consolidation; see `PROVENANCE.md` for sources and exclusions.

Stdlib-first: the kernel, contracts validation and
`render.py --validate-only` need only Python 3.12 (3.10+ untested). Rendering needs
optional Pillow + ffmpeg (see `requirements.txt`).

## Layout

- `kernel/studio_v1.py` — registry loader/verifier, capability lookup,
  production-manifest validation, external selector adapter, benchmark
  registry loader. Never renders, spends, publishes or moves files.
- `contracts/` — JSON Schemas (draft 2020-12) + `capability-interface.md`
  + example manifests/scene contracts.
- `registries/` — **example** registries (capabilities, assets,
  format-packs), sanitised for portability (below).
- `engines/<engine>/capability.json` — per-engine capability records.
- `benchmarks/benchmarks.json` — benchmark registry (evidence external).
- `production_template/` — structured-scene renderer + QA
  (`render.py`, `qa.py`, `scene.schema.json`, demo scene).
- `prompts/yusuf/` — Yusuf/Mama character spec summary + cast config.
- `animation_helpers/` — reusable, opt-in authored acting curves and deterministic cloud material painting; see [helper README and MIT attribution](animation_helpers/README.md). No engine replacement or mandatory dependency.
- `tests/` — stdlib `unittest` suite, passes in a fresh copy.

## Quick start

```bash
cd packages/creative_studio
python3 kernel/studio_v1.py verify
python3 kernel/studio_v1.py capabilities
python3 kernel/studio_v1.py capability geography
python3 kernel/studio_v1.py validate-manifest contracts/examples/documentary-production-manifest.example.json
python3 kernel/studio_v1.py benchmarks
python3 production_template/render.py production_template/examples/demo-all-types.scene.json --validate-only
python3 -m unittest discover -s tests -v
```

## Example registries and path roots

The shipped registries are sanitised examples, not the live studio
registry or an installed universal renderer. Consult the private shared asset reference index (see authorized canonical index) and Houma production index (see authorized canonical index) for actual current dependencies and status. No new Dropbox activity.

- Package-relative paths (e.g. `kernel/studio_v1.py`) ship in this
  package and carry `exists: true`; `verify` checks them on disk.
- `${STUDIO_ROOT}/...`, `${YOUSSEF_ROOT}/...`, `${SKILLS_ROOT}/...`,
  `${TOOLS_ROOT}/...` paths point at material external to this package
  (experiment trees, media, skills) that is **not** shipped. They carry
  `exists: null` + `external: true`: unverified in this checkout, and
  never counted as drift.
- Voice IDs and credit counts are scrubbed to `<VOICE_ID_FROM_CONFIG>`
  / `<credit-count-scrubbed>`; supply real values via your own config,
  never in a committed registry.

To use against a real studio tree: copy `config.example.json` to a
private config, fill in the roots, and point `CREATIVE_STUDIO_CONFIG`
at it (or export `STUDIO_ROOT` etc. directly — environment wins).
Then, in your live registry copy, set `exists: true/false` on the
external entries: from then on `verify` reports drift whenever a
declared path disagrees with disk (declared-true-but-absent or
declared-false-but-present), exactly as the original kernel did.
Honestly-labelled `exists: false` + absent is reported as
`labelled_missing`, not a failure.

The scene-method selector is external and not shipped: set
`STUDIO_SELECTOR` (or `STUDIO_ROOT`, for the conventional location)
before using `studio_v1.py select <tags...>`. The path verifier checks local presence and declared status, not whether an external engine/asset is usable. `exists: null` is unverified.

Format-pack IDs are nonempty strings in the schemas; the manifest validator checks membership in the loaded registry. Pick the renderer appropriate to each production. The Houma adapter uses its own authorized compatible source assets and production clock, not a default renderer or voice for new worlds. Current film approvals remain in the canonical production index.

## Production template

`production_template/README.md` documents the scene format. Honest
label: animated documentary graphics — not character animation.
`--validate-only` is stdlib-only; rendering requires Pillow (libraqm
build for Arabic RTL shaping) and ffmpeg on PATH, and fails with a
clear error when either is missing. `qa.py` requires ffmpeg/ffprobe;
Pillow only for its contact sheet.

Production manifests may carry three optional lightweight blocks
(owner-approved 2026-12-24, no separate subsystem): `originality`
(sources with kind/rights/authorization/transformation + evidence-pack,
script and edit-decision refs — the reused-content appeal pack),
`production_cost` (owner minutes, agent minutes/tokens, CPU minutes and
cash kept separate; agent time is never free or owner time) and
`outcome` (measured views, economics, and a scale/iterate/park/reject
decision). `validate-manifest` checks them.

**Commercial gate:** `status=publishable` means ready for commercial
publishing, so originality/provenance/authorization records must be
complete there: evidence-pack ref, script and/or edit-decision ref,
disclosure statement, and every source listed with provenance ref,
transformation, `cleared`/`not-applicable` rights, plus an
`authorization_ref` for licensed/authorized/campaign sources.
Explicit scene/manifest rights declarations must be `cleared` or `not-applicable` for a `publishable` claim, and blocked/failed/not-ready scene or manifest production-readiness declarations reject it. Historical (`published`) and internal manifests stay backward-compatible with absent optional blocks; declared unknown/unverified/blocked sources still fail publishable/published claims. Re-publishing a historical item commercially goes back through the publishable gate. Structural/declaration validation is not actual rights verification, artistic QA, or explicit owner publication approval; all remain separate gates. No validator publishes.

**Economics** (owned channels and paid clipping campaigns alike,
`outcome.revenue_stream` says which) keeps five stages distinct:
`revenue_estimated` (platform estimate), `earnings_approved_unpaid`
(approved, not yet paid), `payments_received` (money actually received —
only this is income; legacy alias `revenue_withdrawn`, same money never
summed), `production_expenses` (authoritative expense total; itemised
`production_cost.cash` is part of it) and `net_profit`, which must equal
payments_received − production_expenses in one currency and may be
negative. Estimated/approved amounts never count as profit.
