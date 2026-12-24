# Provenance — packages/creative_studio

Fragment for the Repo B (`media-studio-software`) provenance record.
Extracted 2026-12-24, owner-approved consolidation. Copy-in only:
originals untouched, nothing moved or deleted. No GitHub remote/push
was performed by this extraction.

## Sources (owner's own work; all-rights-reserved proprietary per Repo B
licence decision, third-party licences preserved where noted)

| Shipped path | Source |
|---|---|
| `kernel/studio_v1.py` | `media-studio/architecture/v1/kernel/studio_v1.py` |
| `contracts/*.schema.json`, `contracts/capability-interface.md`, `contracts/examples/*.json` | `media-studio/architecture/v1/contracts/` |
| `registries/{capabilities,assets,format-packs}.json` | `media-studio/architecture/v1/registries/` (sanitised, below) |
| `engines/*/capability.json` (9) | `media-studio/architecture/v1/engines/*/capability.json` (sanitised) — required by `test_conformance.py` |
| `benchmarks/benchmarks.json` | `media-studio/architecture/v1/benchmarks/benchmarks.json` (sanitised) — required by `test_conformance.py` |
| `production_template/{render.py,qa.py,scene.schema.json,README.md,examples/demo-all-types.scene.json}` | `media-studio/shared-assets/production-template/` |
| `prompts/yusuf/cast.js` | `youssef-kay3awed/studio/engine/cast.js` (owner-approved Yusuf specs/prompts) |
| `prompts/yusuf/character-spec.md` | Summary written at extraction from `cast.js`, `youssef-kay3awed/studio/README.md`, and the locked design-B decision |
| `tests/test_studio_v1.py`, `tests/test_conformance.py` | `media-studio/architecture/v1/tests/` (adapted, below) |
| `tests/test_production_template.py`, `README.md`, `config.example.json`, `requirements.txt`, this file | New at extraction |

## Changes made during extraction

1. **Registry sanitisation (known clean-env failure).** Original
   registries referenced external experiment/media paths; the drift
   test failed outside the original tree. Now: shipped files are
   package-relative with `exists: true`; external paths are
   `${STUDIO_ROOT}` / `${YOUSSEF_ROOT}` / `${SKILLS_ROOT}` /
   `${TOOLS_ROOT}` placeholders with `exists: null` + `external: true`
   (unverified, never drift). Roots resolve from environment or a
   `CREATIVE_STUDIO_CONFIG` JSON file. Setting `exists` true/false in
   a live copy re-enables full drift detection (proven by a synthetic
   drift test). Same placeholder treatment inside engine capability
   records and the benchmark registry.
2. **Scrubbed:** voice IDs → `<VOICE_ID_FROM_CONFIG>`; credit counts →
   `<credit-count-scrubbed>`; all absolute/home paths → placeholders.
   Voice *names* and locked audio settings (atempo/LUFS/speed) kept.
3. **Kernel:** package-relative roots instead of the original
   `architecture/v1` layout; placeholder resolution; selector via
   `STUDIO_SELECTOR`/`STUDIO_ROOT` (graceful when unconfigured);
   `verify` additionally reports `unverified_external`; benchmark path
   reported package-relative. Dimensional-status, manifest-validation
   and drift semantics unchanged.
4. **Production template:** Pillow import optional — `--validate-only`
   is stdlib-only; rendering without Pillow/ffmpeg exits 2 with a
   clear error. `qa.py`: missing ffmpeg/ffprobe is a clean FAIL;
   Pillow only gates the contact sheet.
5. **Tests:** adapted to package layout; selector adapter proven
   against a synthetic selector (real one is external, not shipped);
   added drift/placeholder/config and production-template tests.

## Exclusions (deliberate)

- All media, episode assets, experiment trees, models, binaries
  (Blender/Bob), vendored third-party clones — registries reference
  them only as external placeholders.
- `production-template/examples/pilot-fog-nets.scene.json` (episode
  scene) and `convert_legacy.py` (not in extraction scope).
- `registries/MAPPING.md` (machine-path mapping table).
- Yusuf episode prompt packs/scripts and character reference images:
  no single canonical prompt file exists — specs were scattered across
  episode notes, so only `cast.js` + a spec summary ship. **Gap:**
  a canonical reusable Yusuf prompt pack still needs owner curation.
- Credentials, voice IDs, credit counts, PII: none shipped (grep-verified).

## Third-party notes

- `production_template/render.py` is original code; its README records
  that Build-Up/Viral Shorts kits (no licence) contributed ideas only,
  no code/prompts/assets.
- `prompts/yusuf/cast.js` is the owner's cast config for a rig adapted
  from ricksclips-style-kit (MIT) — the kit code itself is **not**
  shipped here; if the rig is extracted later, its MIT notice must
  travel with it.
