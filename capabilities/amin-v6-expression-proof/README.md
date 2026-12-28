# Amin V6 • private expressive portrait study

Technical review only. Keep the canonical performance, static identity target, story and Darija untouched. This is the artist's previous V6 portrait with twelve additional expression groups. No new character sign-off or animation. Eyebrows and stubble use barycentric offsets sampled on the actual identity. Hair under the hat stays static. The six verified EXRs are separate to avoid duplicating 305 MiB.

## Use with the existing Studio worker

Restore the maps following [[2026-12-28 - Houma V5 fresh cloud recovery verified]]. From the existing recovery copy, put the six EXRs at bridge/input/derived_maps/ with the exact filenames and SHA256s in bridge/manifest.json. Use a fresh folder. No new external download is needed once the texture restore is present. The V6 polo and original embedded images are packed. Native working scene is Scene.001. The saved camera uses a closer portrait framing to inspect eyes and mouth. For standard V6 wardrobe framing return to ortho_scale 0.54, elevation/aim 1.53 m.

Use Blender 4.3.2 on Linux. Use the separately preserved verified Studio V2 runner and contract; not duplicated in this code-only package. For shared cloud renders, acquire the normal Studio render lock before each process. Every output folder and generated queue path must be new. Use the existing paths below from this archive root.

```bash
python3 queue_poses.py bridge/manifest.json poses.json new-jobs.json
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P studio/run.py -- bridge bridge/manifest.json new-jobs.json keep new-warm
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P studio/run.py -- bridge bridge/manifest.json pair.json cold new-cold
python3 decode.py new-warm new-cold
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P studio/run.py -- bridge bridge/manifest.json pair.json fit new-fit
```

Edit a copy of poses.json. Each entry is an absolute expression with optional camera angle. The compiler writes all 48 aliases, clearing previous controls, so the brows and jaw stubble always receive the same weights as the skin. Use the copy's compiled jobs with Studio keep. Individual sliders in Blender are independent by design because the reviewed adapter disallows drivers. A hand-edited head-only key will not drive the hair. The twelve controls are not validated at every extreme or in arbitrary combinations. Use a fresh derivation after changing the base identity. No claim of perfect deformed root orientation, teeth, seal, lash, wetline, cloth, gaze, weight transfer or timing. The temporary fit test uses the rest cage with all torso triangles.

## Rebuild or check

The editable file is preserved separately in the private production package and is not included here. For an independent rebuild, point V6 at the exact previously verified AMIN-V6-TAILORED-CANDIDATE.blend and MAPS at the folder of six EXRs. Restore the twelve pinned CC0 inert NPZ files from the private production asset archive into data/. The code-only review package does not contain the .blend, maps, morph data or render assets. No third-party plugin, network code or donor scripts are needed. After building, copy the six exact EXRs to the new folder's input/derived_maps/ before running the worker. Do not reuse a different manifest across .blend versions. Blender save hashes can change.

```bash
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P build.py -- "$V6" "$MAPS" new-bridge
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P verify.py -- "$V6" bridge
```

verify.py reads jobs.json beside the script and writes a new qa.json there. The recorded result is in the private production archive’s measured/qa.json. It checks all Basis and identity coordinates, face connectivity, seven UV sets, cap mesh vertices, scalp hair point positions, polo coordinates and topology, new deltas and six texture files. Extra head-on ray samples are geometric witnesses. Material 0 is iris, 1 mouth, 2 pupil, 3 sclera/cornea, 4 face, 7 tearline. Rays use only evaluated head/body triangles sampled every 0.25 mm, no transparency, refraction or lashes. These counts do not represent pixels or certify contact.

## Provenance

[CharMorph-Vitruvian config](https://github.com/Upliner/CharMorph-Vitruvian/blob/c252d1fc7f00ba59d87b66b3d32fa3471fc6ee44/config.yaml) credits Sean Buckley, Olaf Delgado-Friedrichs and additional contributors. Published CC0 for Vitruvian, including the author's morphs and blendshapes. The selected original [L3 data](https://github.com/Upliner/CharMorph-Vitruvian/tree/c252d1fc7f00ba59d87b66b3d32fa3471fc6ee44/morphs/L3) are indexed by filename, Git blob ID, SHA256 and size in pins.json. The checks used the recovered tree, bounded ZIP contents and NumPy allow_pickle=False. No hair package, add-on code, weights or runtime was imported from either proposed plugin. Prior V6 preserves Namuhekam's CC0 polo and existing private art. Keep this work private.

