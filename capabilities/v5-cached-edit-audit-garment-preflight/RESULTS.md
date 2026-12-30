# Houma • measured character revision audit

28 December 2026. Private technical pass on the V5 still. Artistic HOLD. The approved static design, 10.67 s native movement, Darija and story were unchanged.

## What actually took time

On this Dot CPU machine Blender 4.3.2 evaluated the 37,436-vertex character Subdivision Surface modifier in 22.928 s of a 22.973 s viewport dependency update. The top garment's subdivision took 0.657 s in parallel. The heavy character mesh has seven UV sets, one active. Its skin and eyes explicitly read VitruvianUV.UDIM. The 10,850 native visible hair curves remained present in every test. No change to samples, lighting, hair, resolution or original asset explains the gains.

A separate conventional direct open plus render took 56.256 s wall with a 21.625 s viewport graph, 26.812 s render graph and 5.25 GiB peak process RSS. A named scene append avoided the duplicate viewport build in a separate 30.362 s trial with exact baseline pixels. These one-off diagnostics use different profiling instrumentation. Absolute times varied from the prior 16.208 s render operation and 34.646 s process at four threads. Use the within-run comparison below. The direct-open measurement is not an additional saving to multiply into that table.

## One queue, three fresh background invocations

CPU Cycles, 4 threads, 320², 8 samples, same frame, no denoise. Each column ran serially as one process in order draft, keep, cold. The cold run used the same named scene append with persistent data off, rebuilding the render graph each time. Timings include writing a PNG. One observation per state, no statistical confidence bound.

| Incremental operation | Cold s | Keep s | Draft s |
|---|---:|---:|---:|
| Front | 32.510 | 28.318 | 8.757 |
| Camera −40° | 27.853 | 1.723 | 1.972 |
| Cap ramp ×0.52 | 28.773 | 1.920 | 2.204 |
| Collar −5 mm | 25.546 | 2.226 | 2.153 |
| Existing shape key 1→0.72 | 21.818 | 5.523 | 3.096 |
| Reset four controls | 23.470 | 7.315 | 3.141 |
| Render sum | 159.970 | 47.026 | 21.323 |
| Process wall | 165.682 | 52.037 | 25.175 |
| Peak RSS GiB | 3.040 | 3.008 | 1.350 |

The four changes alone took 103.990→11.392 s on full UVs. The six-image batch was 3.18× faster including startup. The persistent full graph took 23.497 s initially, under 0.001 s for camera, cap and collar updates, then 2.813 s for the shape key. Cold graphs took 19.190–28.190 s. Each launch verified the scene and six maps in 0.99–1.08 s then loaded/configured the scene in 0.049–0.097 s. Other non-render wall time including Blender startup, script imports, final checks and shutdown was about 2.8–4.5 s. No isolated OS launch attribution.

Decoded RGBA matched exactly for every keep/cold pair and the prior front baseline. The camera, material, transform and deformation changed 57,538 / 11,463 / 11,231 / 21,620 pixels from the previous image. Reset matched start in every mode. Draft differed from cold in 14 / 8 / 9 / 8 / 7 / 14 pixels per 102,400, max channel difference 7/255. Draft saved startup and memory but was not consistently quicker for warm simple edits. Frame data, source SHA, RSS, traces and decoded hashes are under measured. No extrapolation to deforming rigs, topology changes, grooming, final sample counts or film time.

## Check garments before shading

Quick cage scan 3.093 s wall (0.383 s inside script, 0.259 GiB peak). It flagged 27 polo and 16 collar polygons intersecting unmasked body triangles. Matched-level evaluated scan 22.593 s wall (19.622 s script, 3.078 GiB peak), 100 polo and 50 collar polygons on denser geometry, respectively 408 and 173 intersecting triangle pairs. Both find trouble on both pieces. Counts across topologies are not comparable. The faster scan is a warning list for artist inspection, not a replacement for final checks. See measured/cage.json for source polygon indices. The source has an empty animation container on the body with no action, drivers or NLA tracks. No rig was evaluated.

## Production time, evidence and decision

* Four recovery archives total 226,075,243 bytes. First and last local archive writes were 98.7 s apart. Six-map rebuild verification followed 20.3 s later, scene reopen record another 31.5 s later. Filesystem milestones include coordination and omit time before the first file. No pure network or acquisition stopwatch. This audit reused the verified local recovery.
* Six parallel first assignments reached studies in about 13 min from 01:12–01:25. All missed artistic acceptance. Amin V3, professional neutral anatomy, V4, authored maps, strand V1, strand V2, then V5 handoffs landed around 01:23, 01:26, 01:39, 01:44, 01:49, 01:55, 02:06. These overlap. Base modeling, sculpt/likeness labor and feedback were not separately timed. Groom V2 renders alone took 35.91 + 34.95 s.
* Core ZIP timestamps span 01:49:48–02:04:22, about 14m34s including one failed material build (missing smooth), fixes, combination, review preparation and archiving. Four logged 640²/24/2-thread renders totaled 108.25 s (12.4% of this artifact interval). Combined script timestamp→saved scene 22 s. Last combined raw→comparison board 104 s. Reopen script→receipt 32 s. These are file intervals, not dedicated artist or compute times. No justified per-character ETA or CPU attribution for the balance.
* A separate frozen wake bake and quick check previously took 17.48 s for 199 curves over 256 frames, zero reported delta. Earlier transfer on matching 163-bone rigs preserved seven expression values and poses over 309 times. Neither times a V5 retarget. V5 has no armature. Full validation, new facial shapes, neck, gaze, grip and garment fitting have unknown costs.
* Inspected the original comparison and new raw outputs. The pale dome, broken neckline, exposed shoulder, stiff brows and generic face remain. A previous fitted face reduced selected residuals 9.02→1.31 without recognition. Prior source projection hit 3,558/8,319 skin vertices and zero cap vertices. Further whole-surface projection or repeated generic morph/groom passes are poor uses of a faster loop.

## Ranked decisions

1. Use full-UV keep for the next actual review batch. Start with one independently recognizable head in neutral front and profile, reserve three-quarter for review against approved art. Check garment intersections early, then verify the evaluated mesh and visual evidence. Use draft only when cold startup or memory matters. One heavy job at a time initially on 9.7 GiB without swap. Parallelize design and technical setup separately. No throughput claim for concurrent renders.
2. For creation, keep the proven rest skeleton, support and phone mechanics separate. Build one identity-specific, artist-authored head and fitted cap, curl and polo components with reusable attachment points. Approve appearance individually before binding. Preserve rest proportions or re-solve and recheck contacts, lids, gaze and f443 dismiss. No validated automatic likeness solver emerged. This is a production recommendation with no measured labor saving yet.

The native production entry used here is the exact saved output and render path of source/combine_daylight.py. GitHub returned 404 for the known private Studio commit 75a23b2. No checkout, central Studio CLI integration, paid or external solver, code push, stable merge, owner computer or new permissions.

