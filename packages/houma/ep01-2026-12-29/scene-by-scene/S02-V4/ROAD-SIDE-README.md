# Houma S02 V4 — road-side cycle placement

Owner correction: bicycle must roll and stop on the paved road beside the curb, never on raised sidewalk or in the center of traffic/pedestrian lane. The existing red cycle, historical wheel geometry, story, timing, all characters and approved HD visual style are preserved. Exact V3 source archive restored from Drive; 351 relevant original dependencies independently hash-identical. One intentional source geometry change: bike_stage.py target y449→499, applies to the entire continuous curb-parallel arrival and stop, shadows and real hand-grip world coordinates. Fix is not a flattened video overlay or per-frame image slide: original wheel spoke motion and physical Taher gait and IK are re-rendered from editable source.

Actual 2× transformed tire contact pixels at rest:
- Front (873,503), road-side curb edge y488.1, clearance 14.9px.
- Rear (1008.5,462.5), road-side curb edge y447.45, clearance 15.05px.
The bicycle and actor advance along the same facade-parallel road trajectory. Handle position follows new cycle geometry, seated/standing actor and pose otherwise unchanged. Both contacts and shadows visible in wide camera at f653–705 and subsequent wide shots. Existing camera, depth-order correction, no female duplicates, shoes, phone, bag, gestures, approved face and modest departure retained. No kickstand deployment: Taher holds the bicycle continuously.

Source replay dependencies included in self-contained archive. Rebuild exact original D031 dry envelope: python prepare_dry.py; SHA must match 6d4e3a4b181f0ffa156376fd3e2bb8ae9191fc4701850ec634c34b3e659c2c8d. Export HOUMA_D031_DRY to absolute output/S02-D031-corrected-dry-recovered.wav. Then run render_hd.py with frame ranges; to fully replay source: [0,632), [632,1120), [1120,1610), [1610,2098). Source uses original 24fps and 2× working stage, native 1280×720 output. Accepted previous exact V3 picture prefix [0,632) is kept by packet copy in delivered V4 picture-only candidate; only remainder rerendered; original V3 AV supplied separately in Drive. For owner-review AV, root muxes exact separately approved audio (not included in picture-only output).

No new paid calls/no new scenes. Source archive preserves actual local scene dependencies, not symlink placeholders, to allow recovery after cloud reset.
