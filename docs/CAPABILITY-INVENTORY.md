# Capability inventory — media-studio-software

Honest status as of 2026-12-24 (sync audit Lane B update: language_bridge integrated, full suite 173 tests), from actual code in this repo.
Classes: **implemented+tested** (code + passing tests + real invocation),
**implemented-unverified** (code exists, not proven operationally),
**partial**, **external dependency** (capability lives outside this repo),
**missing**. Documentation, registry entries and unit tests alone are not
proof of production capability. Interpretation is always an agent layer;
these tools return deterministic measurements with provenance.

Commercial optionality (owner principle 2026-12-24): this software may
eventually be licensed or sold. Keep modular packages, documented
interfaces, replaceable providers, commercial-license-compatible
dependencies, and customer configuration separated from engine logic
(channel profiles are that separation). No SaaS/billing/dashboard or
speculative features are built for that possibility. Licence column:
proprietary = our code, all rights reserved; check THIRD_PARTY_NOTICES.md
before any commercial distribution.

## Headline counts

| Class | Count |
|---|---|
| implemented+tested | 13 |
| implemented-unverified | 5 |
| partial | 5 |
| external dependency | 9 |
| missing | 7 |

## media_intelligence

| Capability | Class | Evidence / limits | Licence |
|---|---|---|---|
| `smi.py video` deterministic forensics (probe, scene cuts, loudness/silence/freeze via ffmpeg) | implemented+tested | 1 of 3 smi tests; real JSON envelope invocations in clean env; supplied media only, no acquisition | proprietary; ffmpeg external |
| `smi.py catalogue` median/outlier math over supplied catalogue JSON | implemented+tested | 1 of 3 smi tests + clean-env invocation; input must be supplied | proprietary |
| `smi.py comments` analysis of supplied comment JSON | implemented+tested | 1 of 3 smi tests; no live comment fetching in this package (GIE YouTube adapter does that) | proprietary |
| `qa_runner.py` technical QA measurements (probe/scan/loudnorm/motion) | implemented+tested | 6 tests shared with extract/merge; measurements only, no artistic judgement | proprietary; ffmpeg external |
| `captions.py` RTL ASS caption builder | implemented+tested | 11 tests shared with asr/design; caption text/timing supplied by caller | proprietary |
| `asr.py` selective transcription wrapper (Darija preset, lazy faster-whisper) | implemented-unverified | config/loading tested; end-to-end transcription + Darija WER not run in clean env | proprietary wrapper; faster-whisper + model external, verify model licence before commercial use |
| `design.py` slide/thumbnail rendering (Pillow) | implemented-unverified | unit-tested paths; full rendering beyond validate-only untested in clean env; RTL needs libraqm Pillow | proprietary; Pillow HPND |
| `extract-scenes.sh` yt-dlp download → scene frames → contact sheets | implemented-unverified | arg-guarded script; yt-dlp binary excluded (pinned 2026.12.12 documented); network pull not run in proof; download rights are caller's gate | proprietary script; yt-dlp Unlicense |
| `merge_score.py` channel merge/scoring | partial | de-hardcoded and tested, but OVERRIDE tables encode a dated 2026-12-23 round; review before reuse | proprietary |
| `language_bridge.py` language routing + Darija adapter interface + phrase timestamp bridge | implemented+tested | 23 tests (fixture/mocked inference); fihrIA-ASR 0.6B + Silero VAD pinned identities only (`ENGINE_PINS`, config `darija_asr`), no weights/runtime bundled, real runner external; synthetic-gold WER 17.6% vs turbo 31.4% (51 words), real-Darija WER/caption readiness NOT established, external language gate required | proprietary wrapper; fihrIA Apache-2.0, Silero/llama.cpp MIT (external) |
| Story-state ledger validator + selective overlap-rescue triggers (`language_bridge.py`) | implemented-unverified | structure/evidence/budget rules unit-tested; thresholds heuristic, no real long-form material run yet; extraction/causal judgement stays agent layer | proprietary |
| Long-form media understanding / narrative extraction | partial | ledger contract + rescue triggers ship (above); no connected-event extraction code; agent interpretation only | proprietary |
| Speaker diarization / visual speaker analysis runners | missing | association helpers exist in clipping; no diarization/face-track runner ships | — |
| Permitted VOD acquisition | missing | no rights-checked acquisition pipeline; metadata access ≠ download authorization | — |

## clipping

| Capability | Class | Evidence / limits | Licence |
|---|---|---|---|
| `clipmint_components.py` candidate/edit primitives (silences, local clips, edit cuts, caption groups, score caps, remap) | implemented+tested | 58 tests; clean-room components, not a pipeline | proprietary; Clipmint MIT attribution in PROVENANCE |
| `hybrid.py` moment candidate selection over supplied signals/segments (arms comparison) | implemented+tested | 8 tests; clean-env JSON invocation; transcript arm honestly skipped without segments | proprietary; ffmpeg signal extraction external |
| Moment-selection rubric + editing playbook prompts | partial | prompts exist; editorial judgement remains agent/owner, no autonomous quality proof | proprietary |
| Autonomous livestream understanding (chat velocity, OCR, reactions) | missing | no chat/OCR/reaction runners | — |
| Source↔clip alignment | missing | known SMI gap; no alignment code | — |
| Reframing / active-speaker render pipeline | partial | smoothing/selection helpers tested; no end-to-end 9:16 render proven | proprietary |
| Complete autonomous clipping pipeline | missing | primitives only; acquisition, understanding, render, QA, publish not joined | — |

## creative_studio

| Capability | Class | Evidence / limits | Licence |
|---|---|---|---|
| Kernel `studio_v1.py verify` registry drift check | implemented+tested | 24 tests; clean-env verify checked 75, drift 0, 70 external unverified | proprietary |
| Contracts (production manifest, scene, asset, benchmark, capability schemas) | implemented+tested | 2 conformance tests; schemas validate shape, not quality | proprietary |
| Documentary graphics production template (validate-only) | implemented+tested | 3 tests; clean-env VALID 5 scenes/21.0s; rendering paths beyond validate-only unverified | proprietary; Pillow/ffmpeg external |
| Registries (capabilities/assets/format-packs, sanitised `${ROOT}`) | partial | entries describe external engines/assets; 70 paths unverified external, not shipped capability | proprietary data |
| Engine capability manifests (9 engines) | partial | 2 marked operational, 7 consolidation; manifests are declarations, engines mostly external | proprietary data |
| Yusuf cast config + character spec | implemented-unverified | config/spec shipped; no canonical prompt pack, no reference assets/voice IDs (by design) | proprietary IP |
| Animation/3D/render engines (Blender, Bob, Three.js etc.) | external dependency | not in repo; licences vary (Bob MIT reported, Sculta GPL-3 subprocess-only, Blender GPL) — commercial distribution needs per-engine review | external, mixed |
| Voice generation (ElevenLabs etc.) | external dependency | provider-side; plan/rights at generation time must be verified per use | external service terms |
| Image/video generation providers | external dependency | replaceable adapters only in principle; no provider code ships here | external service terms |
| Publishing pipeline | missing | owner approval gate manual; no publisher code | — |

## channel_profiles

| Capability | Class | Evidence / limits | Licence |
|---|---|---|---|
| Channel profile contract `channel-profile/1` + validator CLI | implemented+tested | 13 tests; both examples validate; stdlib only | proprietary |
| Example profiles (Youssef real, SAMPLE clipping) | implemented+tested | validated in tests; sample is not a brand commitment | proprietary |
| Channel recommendation / portfolio planning | missing | agent + GIE evidence responsibility; deliberately not software here | — |

## Cross-cutting external dependencies

| Capability | Class | Notes | Licence |
|---|---|---|---|
| ffmpeg/ffprobe | external dependency | system binaries, not vendored | LGPL/GPL build-dependent |
| yt-dlp | external dependency | standalone, pinned version documented | Unlicense |
| faster-whisper + ASR models | external dependency | lazy import; model licence check required | MIT code; model varies |
| Pillow (+libraqm for RTL) | external dependency | pinned 10.2.0 | HPND |
| Scheduling/orchestration/delivery | external dependency | Muse cron today; Rally/terminal/cron can invoke CLIs; no harness in repo | operator-side |
| Credential storage | external dependency | env vars / secure providers; never in repo | provider terms |
