# Studio history and optimization archive

**One active source tree, one frozen history.** At owner request on 30 December 2026 the active integration PR excludes hundreds of repeated scene-version snapshots and retired experiments. The complete verified history is retained at private GitHub commit [7565427da028b25bce783166e5ffc9224e220b18](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18), with stable branch `archive/studio-full-history-2026-12-30`. All nine previous branch tips are ancestors; no old branch, source, checksum receipt, or Drive asset was deleted. This archive is not a competing production engine.

## What stays active

Shared packages, voice/contact/movement and quality tools, clipping/ASR, regional diagnostics, reusable Studio movement library, the actually used Astra profile-walk study, exact selected Director R1c replay and compact production index/docs. The active benchmark scorer has an offline test target. Experimental 3D methods are not automatically adopted.

## What lives in the archive

- [Scene-by-scene original versions S02–S07](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18/packages/houma/ep01-2026-12-29/scene-by-scene) — dependency copies, replay scripts, source receipts and superseded variants.
- [Previous Astra revision](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18/packages/houma/ep01-2026-12-29/astra-revision), [opening continuity](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18/packages/houma/ep01-2026-12-29/continuity-opening) and [earlier QA repairs](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18/packages/houma/ep01-2026-12-29/dot-qa-repair).
- [Complete optional capability archive](https://github.com/0xSSfL/media-studio-software/tree/7565427da028b25bce783166e5ffc9224e220b18/capabilities) — cached render/edit audit, OIDN CPU, live correction runner, stance contact, phone grasp, face channels, actor material attributes, EasyWeight/PBR/Diffeomorphic/TripoSR proofs, and their docs/tests/evidence. Includes known limitations and preserved failed trials.

Full archive verification: 378 package tests + 22 offline capability tests passed, 54 manifest entries verified, 1,055 files scanned with zero findings. These are source/evidence checks, not claims that every trial is useful in current production.

## Restore

Use the exact archived commit in a separate checkout. Use [the private production index](https://drive.google.com/file/d/1QvsEWOfPIwD8Gt0U7sB-OCIDDntrl_gf/view) for authorized original binary assets, video/audio and editable dependency archives. Do not copy full historical directories back into main. Lift a reusable component with tests only when it solves a current production need; keep the source, provenance and actual output evidence.
