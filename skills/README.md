# Studio Skills — modular, platform-independent

Reusable operating skills for every authorised Studio agent (Main, Dot,
Muse 2/clipper, Rally agents, future agents on any model/platform).
A skill is a `SKILL.md` with YAML frontmatter (`name`, `description` =
activation condition) plus workflow, tools, canonical references, proven
examples and acceptance criteria. Any agent that can read Markdown can use
them; Rally discovers them by scanning `skills/*/SKILL.md`.

## System of record (never blur these)
- **Obsidian AI Workspace** = knowledge, decisions, corrections, lessons.
  Canonical vault (Drive): `1ayO2iaPwth4emBXM35JoGZ0WPHF4Qer8`;
  AGENTS `149RNraN505ESffq1VPhimTJ_5IySY_uA`; Index
  `1r2vtT0pXUKuq98PjsgDiB3StxDdr_ir-`; Decisions (CSI-D21)
  `1S1A6zw6ceCmD7ol_wEWmjr95O5DltY68`; Writers Room
  `1uQLchiR30GgOJuQzqqFLuLbzsoO9xabS`; Studio Project Index
  `1GyY-A-XpF7QvfnmbRjouf6lPy1AmdHme`.
- **GitHub (this repo)** = reusable skills, software, tests.
- **Rally** = execution, coordination, skill discovery.
- **Google Drive** = production assets, references, finished deliverables.
  N Income Studio `1FqigHODUg2g-No69xg8TGKBYdfIzo2KT`.

## Knowledge-first receipt (mandatory before execution)
Every brief carries: canonical links + version/date, applicable owner
decisions/evidence, how they change the action, only stale facts to verify.
Search miss → open the canonical index/folder directly, never infer absence.
Lead/QA reject missing or stale receipts.

## Production law CSI-D21 (permanent)
Build → Review → Improve → Continue. Preserve approved baselines; modify
existing scenes/camera/poses/timing/movement instead of rebuilding; version
and compare revisions against baseline; retain only improved non-regressive
results; continue remaining scenes concurrently; no perfection chase, no
restarting successful work.

## Incumbent gate
Before replacing an established solution: carry incumbent + exact benchmark +
owner feedback + rejected experiments; compare matched quality/cost/
reliability/rights/limits. Test approval ≠ adoption/spend/release. Keep
incumbent + rollback until evidence + explicit owner approval.

## Skills index
| Skill | Use when |
|---|---|
| [clipping](clipping/SKILL.md) | Detecting/selecting/transcribing/rendering/packaging/publishing streamer clips + paid campaigns |
| [video-analysis](video-analysis/SKILL.md) | Reverse-engineering any reference video/channel (Nouh, TOI, Last One Alive, Daily Clips Central) |
| [storytelling](storytelling/SKILL.md) | Premise, screenplay, Darija what-if, episode structure |
| [character-animation](character-animation/SKILL.md) | Character design, rigs, body acting, motion quality |
| [cinematography](cinematography/SKILL.md) | Camera, staging, lighting, shot direction |
| [voice-darija-audio](voice-darija-audio/SKILL.md) | Voice casting/TTS, Darija dialogue, mix, lip-sync timing |
| [video-editing](video-editing/SKILL.md) | Edit assembly, pacing, openings, Shorts, masters |
| [thumbnail-packaging](thumbnail-packaging/SKILL.md) | Thumbnails, titles, tags, descriptions |
| [quality-review](quality-review/SKILL.md) | Independent QA before owner/publish |
| [publication-commercial](publication-commercial/SKILL.md) | Publishing, analytics, campaigns, revenue |

## Improving skills
Skills improve through real production only: owner correction → update the
skill + Obsidian lesson in the same change; audience data → packaging/
publication skills; failed QA → acceptance criteria. Validate with
`python3 skills/tools/validate_skills.py` (also run by `make test`).
External skills/tools: adopt proven techniques only after licence/security/
overlap check and a matched benchmark vs the incumbent (see incumbent gate).
