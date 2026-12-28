# Amin V5 • private still review

Internal use only. Art HOLD. Run the source on the recovered combined portrait. No model, texture, animation, credential or third-party code is distributed here. A new cast, final shot or different source hash needs its own validation.

## Run

Use Blender 4.3.2 on Linux. Work from this directory. Use the exact output/AMIN-V5-DAY-CAP-GROOM-AUTHORED-COMBINED-ART-HOLD.blend and six sibling input/derived_maps EXRs from the 28 December cloud recovery. The private core and restoration steps are in [[2026-12-28 - Houma V5 fresh cloud recovery verified]]. Keep the existing source directory intact. Pass the absolute file path as V5. Every output path below must be unused.

```bash
export V5=/absolute/path/to/core/output/AMIN-V5-DAY-CAP-GROOM-AUTHORED-COMBINED-ART-HOLD.blend
blender -b --factory-startup --disable-autoexec --debug-depsgraph-time -t 4 --python-exit-code 1 -P v5_review.py -- "$V5" keep changes.json keep-run
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P fit_check.py -- "$V5" cage quick.json
```

Use keep by default. It appends the actual Scene as local data into an empty background job, then renders the named scene directly. This skips opening a heavy second viewport graph. Render once per edit with persistent Cycles data. Every job is ephemeral. Nothing is saved into the .blend. The command starts one Blender instance for the entire JSON list, and exits when it is done. Starting a new command pays the cold cost again.

The example list is a diagnostic, never a design recommendation. To review three views replace it with a new file such as `[{}, {"view_deg":-40}, {"view_deg":40}]`. The first empty entry uses the saved front. Edits accumulate. A specified value is absolute relative to the original, not additive. Up to 24 entries. Use an isolated new output directory per run.

| Field | Meaning | Original |
|---|---|---|
| view_deg | Camera angle from −70 to +70 degrees using the original portrait aim | 0 |
| cap_gain | Multiplier 0.25–1.5 on crown and bill ramp RGB, linear | 1 |
| collar_mm | Collar object vertical offset −8 to +8 mm | 0 |
| identity | Existing V4 shape key 0–1. A cache stress test only, with no groom or eyelid refit | 1 |

Mode cold keeps seven UV sets and disables persistent data. Mode draft retains just the active VitruvianUV.UDIM in RAM and uses persistent data. The draft shortcut changes pixels. Never use it for output, export, rig transfer, UV editing, new materials or untested sources. Check proposed readouts on full settings before review. The saved .blend contains seven layouts regardless of preview mode.

## Independent checks

Run the first command twice more with `cold changes.json cold-run` and `draft changes.json draft-run` as the last three arguments. Use `python3 compare.py cold-run keep-run draft-run` with Pillow and NumPy for the supplied six-entry queue. It checks containers against receipts, decodes RGBA, measures per-image deltas and fails on stale output, failed reset or a full-UV cache difference. Compare reported decoded hashes to the included evidence. PNG containers can differ. Each launch overwrites nothing.

The static fit check uses the active native identity coordinates with the unsubdivided shirt and collar in cage mode. It reports intersecting triangle pairs plus unique zero-based polygon indices on each side. Inspect those regions in a disposable model copy. To verify modifier results rerun with `evaluated detailed.json`. The second path uses the evaluated viewport geometry with matching subdivision levels and enabled thickness modifiers. Indices from evaluated meshes cannot be applied to the cage. Both skip the transparent torso material in slot 9. The check does not measure distance, fit quality, exposed area, under-cloth collisions in hidden skin, occlusion, cloth dynamics or any moving body. Geometric intersections require review. A clean result alone cannot approve clothing.

## Boundaries

The entry is the native output of V5 source/combine_daylight.py, using its actual camera and bpy.ops.render.render(write_still=True) path. It deliberately avoids rerunning the one-off builder, which references separately stored wardrobe, groom and head assets, detaches the garment rig and masks torso faces below 1.444 m. Changing those sources requires rebuilding and revalidating the adapter. No stable integration or animation execution. The older 163-bone wake is separate and untouched. No solver for likeness, garment tailoring or simulated hair is implied.

