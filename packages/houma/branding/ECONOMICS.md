# Houma — economics: measured-known + template

Rule (owner, permanent): separate **owner time / agent time+tokens / CPU-render / cash**;
one-time vs marginal; QA included; **unknown is GAP, never zero**. Cash $0 under G0 is a
fact about spending, not a claim that production is free.

## Measured / known so far (2026-12-24, from project files)
| Item | Value | Source |
|---|---|---|
| Cash spent (environments) | $0 (G0) | `environments/README.md` |
| Environment plates | 4 plates × 3 light grades, 1152×2048 | `environments/README.md` |
| Character parts (assets-v2) | 217 parts, 4 characters, heads ~490–536 px | `assets-v2/README.md` |
| EP2 script | 204 dialogue words, 47 lines, ≈2:05–2:20 target | `story/SCRIPT-EP2.md` §2 |
| Baseline renders | 100 s episode + 25 s scene, 720×1280 | `baseline/` |
| Voice | Temporary placeholders; ElevenLabs selected, not yet costed | BIBLE §8 |
| Branding pack (this) | $0 cash; Pillow local render; agent time/tokens **GAP** (not metered per task) | this folder |
| Owner time | **GAP** — approvals/reviews not time-logged | — |
| Agent time/tokens per asset/episode | **GAP** — no per-task metering captured | — |
| Render CPU time | **GAP** — not logged in baseline | — |
| Revenue | $0 — nothing published; YPP Feb-2027 rules noted in memory, income modelled = inference, not booked | MEMORY.md |

## Per-episode template
Fill `economics-template.csv` per episode (one row per cost line). Columns enforce the split:
`episode, phase, item, owner_min, agent_min, agent_tokens, cpu_min, cash_amount, cash_currency,
one_time_or_marginal, reused_asset_ref, evidence_ref, notes`.
- **Phases:** story / assets / voice / animation / sound / edit / thumbnail-title / QA / packaging.
- **Marginal cost of episode N** = sum of `marginal` rows only; report one-time (cast, plates,
  identity) separately with an amortisation note (e.g. ÷ episodes produced so far — state N).
- **Reuse credit:** log `reused_asset_ref` when an asset is reused instead of rebuilt;
  reuse rate = reused shots ÷ total shots is the efficiency metric that matters.
- **Voice costing (when ElevenLabs starts):** characters generated, retakes, per-line stems,
  licence tier — cash row + agent row; never bury in "production".
- **QA is a cost line**, including independent review and rework loops (defect register fixes).
- **Decision use:** compare marginal cost + owner minutes across episodes; a format is
  scalable only if marginal cost falls or holds while quality gates pass. Revenue scenarios
  stay in a separate inference section, never netted against measured cost as fact.

## Instrumentation to add (cheap, next episode)
1. Renderer logs wall-clock + frames + resolution per render (CPU row stops being GAP).
2. Agent tasks log start/end + model; tokens if the harness exposes them, else GAP stated.
3. Owner review minutes: one line per review session, self-reported, rounded.
4. Asset manifest already exists (assets-v2/environments) — reference it, don't duplicate.
