# Studio opt-in capabilities — preserved source (2026-12-27)

Opt-in only, not production-ready acting. Sanitized: own scripts, versioned addon manifests, tests, docs/receipts only.
Excluded: private art, recordings, raw models/meshes, videos, credentials, personal paths, third-party binaries/weights/source trees, private Drive links.

- easyweight-rig-qa: EasyWeight 1.1.3 weight-island audit confirmed; Pose Shape Keys 1.0.0 compatible, not executed. GPL-3.0-or-later manifests pinned.
- cc0-pbr-preset: Poly Haven beige_wall_002 CC0 plaster preset; subtle at wide scale, close-wall experimental only.
- diffeomorphic-retarget: Diffeomorphic BVH Retargeter v4.4.0 + CMU motion import PASS; grounded contact/acting HOLD.
- triposr-cpu-guide: TripoSR MIT local CPU shape guide PASS; production character/rig HOLD. Weights not included (1.68GB, pinned hash in HANDOFF).

## Consolidated capability catalogue

These are preserved in the Studio repository for reuse, **not automatically enabled**. Historical 3D capabilities do not replace the approved cartoon direction.

- [Cached edit audit and garment preflight](v5-cached-edit-audit-garment-preflight/README.md) — measured cache/review and fit diagnostics, prior character test scope.
- [V2 live correction runner](v2-live-correction-runner/README.md) — batch parity and CPU denoise experiment; live mode remains experimental.
- [OIDN CPU adapter](oidn-cpu-adapter/README.md) — optional preview adapter, do not sacrifice render fidelity.
- [Actor material attributes](actor-material-attributes/README.md), [motion and face channel adapter](motion-adapter-face-channels/README.md), [phone grasp/dismiss](phone-grasp-dismiss/README.md), [stance contact](stance-contact/README.md), [Amin expression proof](amin-v6-expression-proof/README.md), and [best-moment benchmark scorer](clipper-best-moments-benchmark/).
- Other optional tools: [regional AV QA](../packages/media_intelligence/README.md), [dual ASR router](../packages/clipping/src/asr_router/README.md), and [Director R1c](../packages/houma/ep01-2026-12-29/director-R1c/README.md).

The original immutable branch `review/studio-capabilities-2026-12-27` retains original source/provenance. Consolidation only reformats matrix operators and whitespace without changing executable Python AST, minimizes maintainer contact details in copied manifests, and updates applicable source checksum lists. Historical measurements and third-party licence notices are retained. No new download, live execution, or claim of artistic readiness.
