# Houma — branding / thumbnail / economics / knowledge pack

**Status:** PROPOSED, G0 — nothing published, sent, bought or uploaded. Owner eye decides.
**Date:** 2026-12-24. **Inputs:** `../BIBLE.md`, `../story/SCRIPT-EP2.md`,
`../assets-v2/` (owner-approved cast, no redesign), `../environments/`.

## Files
| File | What |
|---|---|
| `IDENTITY.md` | Name treatment, typography, palette, thumbnail language (lightweight system) |
| `identity-sheet.png` | Wordmark lockups (cream + door-teal), avatar, palette swatches |
| `avatar-1024.png`, `avatar-small-proof.png` | Four-head avatar + 128/98/64/40 px proof |
| `EP2-THUMBNAILS-TITLES.md` | 3 concepts, honesty check, title options + pairings |
| `thumbnails/ep2-{a,b,c}-*-1280x720.png` | Rendered concepts from approved assets only |
| `thumbnails/ep2-mobile-proof-320.png` | All three at actual 320×180 feed size |
| `brand-tokens.json` | Machine-readable palette/type/thumbnail rules |
| `ECONOMICS.md` + `economics-template.csv` | Measured-known ledger + per-episode template |
| `SOFTWARE-INTEGRATION.md` | media-studio-software integration notes (notes only, no code changed) |
| `channel-profile.houma.proposed.json` | Proposed `channel-profile/1` profile, validated locally |
| `build_branding.py` | Reproducible renderer (Pillow, existing assets, no generation) |
| `../obsidian/` | Obsidian-ready Bible / Playbook / Decisions notes — **vault not written** |

## ⚠️ Source conflict found (not silently resolved)
`BIBLE.md` colour anchors (Amin striped cap, Souad teal hijab) **disagree** with the
owner-approved `assets-v2` cast (Amin red backwards cap + teal stripes, Souad magenta
hijab + yellow dress, Hassan navy cap + orange, Taher green + big glasses).
This pack follows **assets-v2** everywhere (approved cast wins, no redesign).
Recommendation: update BIBLE §2 anchors to match assets-v2 in the next bible revision —
flagged in `../obsidian/Houma — Decisions.md` as a proposed decision, not applied here.
