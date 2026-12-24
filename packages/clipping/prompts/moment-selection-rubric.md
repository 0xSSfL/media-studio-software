<!-- Provenance: copied 2026-12-24 from viral-clipping
execution/clipping-re2/ai-editorial/RUBRIC.md (AI Editorial Selection
Rubric v0.1, 2026-12-23), the operational moment-selection rubric used by
the editorial/critic agent workflow. Verbatim except this header.
See ../PROVENANCE.md. -->

# AI Editorial Selection Rubric v0.1 (2026-12-23)
Labels FACT/INFERENCE/HYPOTHESIS/GAP. Heuristic score ≠ measured confidence ≠ audience performance (FIXES2 separation kept).

## Hard gates (any fail = reject or re-boundary, never owner rescue)
1. Rights class A/B only (own/authorized/licensed/campaign); unknown/unauthorised = reject. Darija unauthorised = NO-GO.
2. Contextual integrity: claim/quote/reaction not misleading out of context; payoff actually in clip; title promise paid inside clip.
3. Standalone: stranger understands premise ≤5s (vertical) / ≤15s (horizontal) without episode lore, or title/hook supplies it in one line.
4. One tension: single idea/beat; second idea = split or reject (compilation dilution control: Jynxzi 44.9M single vs 249K Top-5).
5. Hook gate: first spoken line/frame is tension, quote, question, number, incident or reaction — filler openings ("Alors ça…", "Et donc…") = re-boundary to hook line or reject. (Tocsin B/C: 6/6 failed this, matching independent QA.)
6. Payoff present + end ≤0.5s after payoff (vertical) / at thought boundary (horizontal); no mid-thought edges.

## Scored dimensions (0–2 each, evidence cited per candidate)
| Dim | 2 | 1 | 0 |
|---|---|---|---|
| Tension type | forbidden/taboo/contradiction/personal threat/absurd+reaction/confession | curiosity question, mechanism | generic topic |
| Specificity | named entity + number/stakes/verdict | entity or number | abstract ("one thing", "comprar un negocio") |
| Self-insertion | viewer test/hypothetical/"you" threat | relatable pain | insider-only |
| Quotability/searchability | aphorism or searchable question verbatim | paraphrasable claim | no quotable/searchable line |
| Causal beat (live/game) | premise→escalation→reaction legible muted | reaction w/o clear cause | skill/praise/promo only |
| Reaction retained | host/chat/reactor payoff in frame | reaction implied | reaction cut |
| Novelty/setting | new setting/format/persona turn | familiar, fresh angle | repackaging (JRE Toons control) |
| Emotional delta | laugh/shock/anger/awe measurable in audio/face/chat | mild | flat |
Reject signals (−): promo/praise/announcement, second-hand mention w/o owned payoff, generic positioning, gimmick w/o curiosity payoff, brand-polished w/o confession, lore-dependent.
Weak signals only (FIXES2): keyword frequency, numbers alone, loudness peaks, heuristic virality scores — ordering, never evidence.

## Format decision
- Argument/explanation/searchable question/evergreen → horizontal 8–20min topic clip (DOAC/Huberman/Brazil cortes economy), invisible editing, title-led.
- Single beat/quote/demo/incident/reaction → vertical 15–60s capsule, first frame = moment, hook ≤8 words.
- Strong moment with both → dual-cut (hololive kirinuki 2:54 beat 8:02; LEGEND capsules + long).
- Never force captions/face-track/fixed duration: visual beat → stage-direction/no captions; argument → captions secondary.

## Title/hook generation rules
Patterns by market (ES minimal question, PT caps claim, AR quote, FR quote/number, EN SHOCKING/ACTUALLY/How-X, Darija 3arbizi only if authorised lane): [entity]+[social action/conflict]+withheld payoff; specific number if real; question if answer in clip. Accuracy check by critic agent against transcript: every title claim must be verbatim-supported; no invented stakes.
