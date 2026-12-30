# BIBLE §2 cast-identity corrections — exact replacement text (draft)

Draft 2026-12-25 (friction lane C/D). **Documentation draft only — repo
`docs/BIBLE.md` was not edited.** Purpose: BIBLE §2/§3 look descriptions
describe a cast that does not exist in the approved assets; a fresh agent
staging from BIBLE describes/stages the wrong people (Test-C FRICTION #3).
Below: each stale claim, the corrected fact, and evidence paths.
Repo state: `media-studio-software` branch
`lane-e/houma-dot-integration-2026-12-25` @ `c57bec2`, paths relative to
`packages/houma/` unless stated.

## Authority order (why assets win)

1. Owner approval 2026-12-24: Director cast + visual language approved,
   "Do not redesign these characters again" — `baseline/OWNER-APPROVAL.md`.
2. Approved cast as built: `assets-v2/README.md` line 3–5 and
   `assets-v2/build_assets_v2.py` `CHARS` config (accessory/torso colour
   classes actually segmented).
3. Corroboration: `branding/IDENTITY.md` §2/§4 (palette sampled from
   assets-v2), `branding/README.md` (explicitly flags BIBLE disagreement),
   `docs/QA-EXCELLENCE.md` row 1, `docs/AUDIT.md` line 5,
   `dot/cinema2_cover.py` (poster redraw of locked silhouettes).
4. `README.md` already warns: "docs/BIBLE.md (proposed v1; section 2
   anchors stale vs approved cast)" — but never says what the real
   anchors are. That gap is the friction.

Manifest `cast`/`legacy_id` values (`cap-striped`, `hijab-yellow`,
`vendor-orange`, `glasses-green` in `assets-v2/manifest.json`) are
**legacy folder IDs, not colour descriptions** — `hijab-yellow` in
particular describes neither the magenta hijab nor (unambiguously) the
yellow dress. Do not quote them as identity. Renaming them is a separate
migration; documenting them as legacy is the minimum fix.

## Corrections, character by character

### Amin
| BIBLE claim | Corrected fact | Evidence |
|---|---|---|
| §2 anchor "Striped cap (always)"; §3.1 "Striped cap (his signature)"; §9 "Amin's cap: Striped" | **Solid red cap, worn backwards.** The stripes are on his **teal-striped shirt/tee**, not the cap. | `assets-v2/README.md:3` "red backwards cap, teal stripes"; `build_assets_v2.py` amin: `accessory="cap-red"`, `torso="teal"`; manifest part `accessory-cap-red`; `branding/IDENTITY.md` amin-red `#C72634` "Amin cap", amin-teal `#00968F` "Amin stripes"; QA-EXCELLENCE row 1 "cap is solid red, not striped" |
| §2 silhouette "hoodie"; §3.1 "hoodie or t-shirt, jeans" | Striped tee is the built torso; no hoodie variant exists in assets-v2. Jeans/lower body as built; **no pyjama-bottoms/slippers variant exists** (EP2 joke «واقف بالبيجامة» is not visualised — identity FAIL in QA). | manifest parts list (single `torso` per character, no variants); `docs/QA-EXCELLENCE.md` rows 1/Identity; `branding/EP2-THUMBNAILS-TITLES.md` "pyjamas not shown because no approved pyjama asset exists yet — do not fake it" |

Downstream stale text that must change with it: `story/SCRIPT-EP2.md`
(cast line, "striped cap" visuals, thumbnail brief, props list),
`story/PREMISES.md` ("jingling inside Amin's striped cap"). The cap-key
gag itself is unaffected — only the adjective is wrong. Cap-off hair is
"a scribble" per QA — do not stage cap-off close-ups until fixed.

### Souad
| BIBLE claim | Corrected fact | Evidence |
|---|---|---|
| §2 anchor "Teal/soft-blue hijab + structured bag"; §3.2 "Neat hijab (teal/soft-blue anchor), long tunic or cardigan over jeans/trousers" | **Magenta hijab + yellow (mustard) dress.** No teal anywhere in her built identity; teal belongs to Amin's stripes and the derb door. | `assets-v2/README.md:4` "magenta hijab, yellow dress"; `build_assets_v2.py` souad: `torso="yellow"`, accessory hijab segmented from `magenta` colour class; manifest part `accessory-hijab`; `branding/IDENTITY.md` souad-magenta `#BE1858` "Souad hijab", souad-mustard `#F0A900` "Souad dress"; `dot/cinema2_cover.py` scarf gradient (magenta) + mustard torso |
| "structured bag" as worn anchor | Bag is a **separate prop** (`props/bag.png`, grip pivot at handle top), deliberately **removed from her body** in assets-v2; she only has it when staged holding it. | manifest notes "Souad bag removed"; `assets-v2/README.md` props section; manifest props entry |

Keep from BIBLE (still true, identity principle): hijab is everyday
identity, styled practically/consistently, never a joke or plot problem.
Only the colour was wrong. Note for staging: her neck pivot sits below
shoulder line (hijab overlap) — see COMPOSITION-RECIPE §2.

### Hassan
| BIBLE claim | Corrected fact | Evidence |
|---|---|---|
| §2 anchor "Orange shirt/apron"; silhouette "Broad, moustache, apron pockets, pencil behind ear"; §3.3 "Orange shirt or apron… pencil behind the ear, apron pockets… Reading glasses on a cord" | **Navy cap + orange body/top.** The cap is his head anchor (BIBLE never mentions a cap). **No apron, no apron pockets, no pencil, no glasses-on-cord exist in the built cast.** | `assets-v2/README.md:4-5` "Hassan (navy cap, orange, moustache)"; `build_assets_v2.py` hassan: `accessory="cap-navy"`, `torso="orange"`; manifest part `accessory-cap-navy`; `branding/IDENTITY.md` hassan-navy `#263446` "Hassan cap", hassan-orange `#F27412`; QA-EXCELLENCE "Hassan has no moustache/apron/pencil in-episode"; FRICTION #3 "no visible moustache/apron/pencil" |
| Moustache (BIBLE §2/§3.3, mannerism "moustache stroke") | **Contested — resolve before writing either way.** Assets claim a moustache exists: `assets-v2/README.md` lists it; manifest notes "Hassan's moustache travels with his mouth layer"; `dot/character_faces.py` "Hassan's moustache lives above his flat mouth and is explicitly kept"; cover poster draws a "signature small central moustache". But two independent viewers report it **not visible in-episode/at staging scale**: QA-EXCELLENCE row 1 + Identity FAIL, Test-C FRICTION #3. | paths as cited |

Recommended BIBLE wording for Hassan until owner/art verdict: "Navy cap +
orange top. A small central moustache is present in the mouth-layer art
but does not read at episode scale (QA + Test C); do not write
moustache-stroke business or thumbnail copy that depends on it. Apron /
pencil / glasses-cord are **not** part of the built cast — if wanted,
they are new approved art, not a description fix." Same logic applies to
"broad": his built proportions are huge head, tiny legs (leg total
≈0.10 h — COMPOSITION-RECIPE §2), not a broad vendor silhouette.

Downstream stale text: `story/SCRIPT-EP2.md` "orange apron, pencil
behind ear", "strokes his moustache", "notebook in his apron",
thumbnail/props lists. Daftar/notebook as a *prop* is fine; apron as
*wardrobe* is not built.

### Taher
| BIBLE claim | Corrected fact | Evidence |
|---|---|---|
| §2 anchor "Green cardigan/sweater"; silhouette "Glasses, slight stoop, notebook or watering can" | **Big round glasses + green top** — this one is essentially correct. Add "big round" (reads at 40 px avatar size) and note glasses layer **includes his brows** (inseparable line art), so brow-expression swaps must not double-draw. No built stoop/notebook/watering-can anchor; those are props/pose, not identity. | `assets-v2/README.md:5` "big round glasses, green"; manifest part `accessory-glasses` + notes "Taher accessory-glasses includes brows"; `branding/IDENTITY.md` §2 avatar proof, taher-green `#23A546` |

### Whole-cast corrections
- **Colour-anchor set (replace §2 table):** Amin red cap + teal stripes ·
  Souad magenta hijab + yellow dress · Hassan navy cap + orange ·
  Taher green + big round glasses. Four-dot order RTL: red, magenta,
  orange, green (`branding/IDENTITY.md` §1).
- **Expressions built:** neutral/happy/shocked/angry/suspicious/sad
  (manifest `expressions`), plus dot `character_faces` extensions
  (e.g. tracking/sheepish used in `dot/proof.py`). BIBLE should not
  promise expressions outside this set without new art. Known defect:
  Souad `brows-angry` is a thin sliver — use `head-angry` or
  eyes-angry+brows-suspicious (`assets-v2/README.md` known limits).
- **Side profiles** have minimal face features (dot eye): walk/profile
  silhouettes only; dialogue in front/three-quarter
  (`assets-v2/README.md`, manifest notes). BIBLE staging guidance should
  say so.
- BIBLE §2 principle text (ordinary clothes, no folklore costume,
  identity = silhouette + one colour anchor + habit) **stays** — it is
  correct and owner-aligned; only the anchor table and §3 Look lines
  are stale. §3 personality/speech/relationships were validated by
  Test C as directly usable (FRICTION "what worked") — do not rewrite
  them in the same pass.

## Exact replacement for BIBLE §2 anchor table (proposed)

```markdown
| Character | Anchor | Silhouette |
|---|---|---|
| **Amin** | Solid red cap worn backwards + teal-striped tee | Young, slim, cap brim backwards, sneakers, phone in hand |
| **Souad** | Magenta hijab + yellow dress | Upright posture; bag is a held prop, not worn |
| **Hassan** | Navy cap + orange top | Cap + orange read first; small moustache in mouth art does not read at episode scale; no apron/pencil in built cast |
| **Taher** | Green top + big round glasses | Glasses (brows inseparable from glasses layer), notebook/watering can as props |
```

And §3 Look lines become: Amin — "Red cap worn backwards (signature),
teal-striped tee, jeans, worn sneakers. No pyjama variant built yet."
Souad — "Magenta hijab, yellow dress, flat shoes; structured bag as a
held prop." Hassan — "Navy cap, orange top; daftar as prop; apron/
pencil/glasses-cord not in built cast." Taher — "Green top, big round
glasses he pushes up before correcting anyone."

## Open decisions for owner (not documentation fixes)
1. Hassan moustache: enlarge/rebuild so it reads, or drop from bible?
   (QA-EXCELLENCE fix list already proposes moustache +apron/pencil
   "if bible-locked".)
2. Amin pyjama variant + cap-off hair: build approved art or restage EP2
   joke? Thumbnails currently must not fake pyjamas.
3. Legacy manifest IDs (`hijab-yellow` etc.): rename with migration, or
   document-as-legacy permanently?
