# Native character fast review (opt-in)

Use one immutable native source per character revision, and a manifest scoped to its asset root. This is a generalized adapter inspired by the verified Codex Amin V5 cache; not a new likeness solver. The manifest may be generated for any approved native scene; only use scenes you generated or inspected. Do not execute embedded code or use unknown external links. The command appends scene data into a factory empty background session and keeps the full Cycles graph, rather than evaluating an extra viewport graph. Every output goes to a fresh directory and the source hash is checked before and after. None of the modes saves a .blend. On the pinned Blender 4.3.2 CPU cloud build, OIDN denoising is disabled explicitly in preview-only renders; receipts report original and effective state. Do not copy this into a final-render pipeline. Copy the source when making permanent corrections.

## Producer workflow

1. Save actual revised native asset into an isolated folder with its relative texture data. Inspect object names and exact camera name; SHA256 the source and each external image. Copy `amin-v5.json` as template and adapt the explicit scene, source, camera, orbit and aliases. No guesses about paths. Only relative file paths inside asset root are accepted; unknown assets or edits fail closed. Pack native images where practical, no linked external libraries. The private V5 benchmark source is separate.
2. Create a queue JSON array e.g. `[{},{"view_deg":-40},{"view_deg":40}]`. Absolute edits relative to original (incremental queue, values not specified preserve previous state): view degrees ±180, object axis offset ±25mm, color ramp gain .25–1.5 and shape 0–1. Alias maps explicitly bind names; not expression execution. Always review full-resolution native output with the intended final render settings before acceptance; keep is a 320px review preview. Mode draft uses 236x236 and four samples; may change appearance. Use new folder per version.
3. Render one process per queue, not one process per view. CPU threads fixed at two for shared cloud. Coordinate heavy jobs; use `flock -x $HOUMA_RENDER_LOCK` only on shared cloud when available, or use your own host-specific lock agreed with team.
4. Run body/cloth cage preflight before render for simple static authored meshes. It measures intersections on the base mesh and relative linear shape keys, excluding explicitly designated body material polygons; cannot certify visual or dynamic fit, no evaluated modifier/runtime rig support. For exact V5 evaluated cross-check use original verified Codex fit_check.py, not this generalized cage check.
5. If cold/keep parity fails on a new scene, use cold mode pending evaluation. No claim of generic motion safety or speed.

```sh
# From this directory, choose absolute paths when launching from other directories.
export ROOT=/path/to/your/native/asset-root
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P run.py -- "$ROOT" amin-v5.json queue.json fit fit-run
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P run.py -- "$ROOT" amin-v5.json queue.json keep keep-run
python -m unittest -v test_contract.py
```

Manifest: `source`, `sha256`, `scene`, `assets` (path→hash), `camera`, `orbit` (center, radius, z offset, aim), `offsets` (alias→object/axis), `ramps` (alias→material/node), `keys` (alias→object/key), `garment` (null or body/garments/excluded_materials). Do not expose deliberate private asset paths by sending a manifest externally. The exact V5 example contains only relative asset names and checksums; no media or copyrighted asset bytes.

## Validated warm corrections on V5 after feedback (live, local only)

**Validated on the native Amin V5 fixture:** separate angle and shape-key revisions rendered after prior receipt in 2.744s and 7.771s, pixel-exact against cold reference. First image 31.574s. Not a guarantee for arbitrary mesh changes. The live mode does not hold a lock while idle and has a bounded 120s lock wait.

Keep one warm worker per character only during active review; it stays in memory for up to 90s after each completed still, exits after 24 jobs or when STOP exists while waiting. Use `HOUMA_RENDER_LOCK` for per-render shared locking (do **not** flock the entire live process because it waits idle). New jobs are declarative JSON, atomic rename, no arbitrary executable instructions. No network, server or broker.

```sh
mkdir new-live-queue
printf '[{}]\n' > new-live-queue/initial.json
HOUMA_RENDER_LOCK=$HOUMA_RENDER_LOCK blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P run.py -- "$ROOT" amin-v5.json new-live-queue live live-results
# In a separate terminal after 00.png and corresponding timing row exist:
printf '{"view_deg":-40}\n' > new-live-queue/01.tmp
mv new-live-queue/01.tmp new-live-queue/01.json
# After that edit has rendered:
printf '{"shape":{"identity":0.72}}\n' > new-live-queue/02.tmp
mv new-live-queue/02.tmp new-live-queue/02.json
# When finished:
touch new-live-queue/STOP
```

Changes persist in memory; queue numbers are sequential and immutable. Use a new output directory, new queue directory, and reset to reference scene for a new revision. For actual authored topology changes, save a new .blend and manifest; start new job, do not mutate an approved asset. This is not a remote-control API.
