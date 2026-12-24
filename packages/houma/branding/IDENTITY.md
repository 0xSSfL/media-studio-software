# Houma — lightweight identity

One rule above all: **the four neighbours are the logo.** No folklore motif, no zellige,
no skyline, no mascot. Ordinary derb, four colour anchors, one Darija word.

## 1. Name treatment
- **Primary name (Arabic first):** الحومة — always Arabic script in Darija contexts.
- **Latin secondary:** `HOUMA`, letterspaced, only under/beside the Arabic or in
  Latin-script contexts (handles, filenames, metadata). Never `L-Houma` in display;
  `l-houma` is acceptable only as a handle/URL slug if `houma` is taken (unverified — check before any account step, G0).
- **Descriptor (optional, small):** حكايات من الحومة — use on banner/about, never in the wordmark.
- **Wordmark:** الحومة set in Noto Kufi Arabic Black, ink `#3A2418` on cream, or cream
  `#FFF3DC` reversed on door-teal `#1F6975`. Under it, **four dots** in cast order
  (RTL: Amin red, Souad magenta, Hassan orange, Taher green) = the four neighbours.
  Dots are the only graphic device; they double as episode/series markers.
- **Clear space:** height of the ة dots on all sides. **Minimum size:** wordmark 96 px wide;
  below that use avatar only.
- **Don'ts:** no outline/gradient/drop-shadow on the wordmark, no stretching, no recolouring
  the dots, no adding a house/roof icon, no Arabic calligraphy flourishes.

## 2. Avatar & banner
- **Avatar:** four heads, 2×2 (Amin, Souad / Hassan, Taher) on cream — `avatar-1024.png`.
  Proofed at 128/98/64/40 px (`avatar-small-proof.png`): colour anchors + silhouettes
  (red cap, magenta hijab, navy cap, glasses) survive at 40 px; faces are texture there, which is fine.
- **Banner:** environment plate 01 (street/hanout wide) with the four full bodies standing
  on the MG ground line, wordmark top-right (RTL start), dots under it. Keep faces out of
  the bottom-left avatar overlap zone. Reuse plates; do not generate a special banner scene.

## 3. Typography
| Role | Font | Why / notes |
|---|---|---|
| Wordmark / display | **Noto Kufi Arabic** Black/ExtraBold | Geometric, neighbourly, reads at distance. ⚠️ Kufi has **no `!` glyph** (verified) — never set exclamations in it. |
| Thumbnails / captions / UI | **Noto Sans Arabic** Black (thumb), Bold (captions) | Has `!`/`؟`, best small-size legibility; proofed at 320 px wide. |
| Latin | DejaVu Sans Bold (current) → any geometric sans later | Letterspace `HOUMA` +18–25%. |
- Verify font licence files before embedding in a commercial product/binary; system Noto
  packages are normally OFL, but this pack did not audit the licence text — GAP, check once.
- Darija orthography in display text follows the bible (كدب not كذب, عاوتاني, تسد عليا).
  One spelling per phrase, locked in `brand-tokens.json` usage, reused every episode.

## 4. Palette (sampled from assets-v2, then locked)
| Token | Hex | Role |
|---|---|---|
| ink | `#3A2418` | Outlines, wordmark on cream, text |
| cream | `#FFF3DC` | Primary background, reversed text |
| amin-red | `#C72634` | Amin cap; primary thumbnail pill; alert/problem |
| amin-teal | `#00968F` | Amin stripes; secondary accents |
| souad-magenta | `#BE1858` | Souad hijab; Souad-led episodes/pill |
| souad-mustard | `#F0A900` | Souad dress; warm highlight (ink text on it, never cream) |
| hassan-orange | `#F27412` | Hassan; hanout/tea/food beats, drawer pill |
| hassan-navy | `#263446` | Hassan cap; grounding dark |
| taher-green | `#23A546` | Taher; system/label beats |
| door-teal | `#1F6975` | Reversed lockup bg, derb door/awning family |
- Backgrounds stay in the environment family: cream blocks, blue awnings, warm daylight.
  Saturated colour belongs to characters and the one text pill — never to a full-frame wash
  except the flat door-teal variant (concept B) used sparingly for prop-led episodes.
- Contrast rule: cream text only on red/magenta/orange/door-teal/ink; ink text on
  mustard/cream/teal-light. Check every pill at 320 px, not at full size.

## 5. Thumbnail language (the repeatable system)
1. **One problem, one face, ≤3 Darija words.** Text is a spoken line from the episode
   (تسد عليا! / عاوتاني؟!), never a summary, never repeated in the title.
2. **Focal hierarchy:** biggest face = who has the problem; second face = who reacts;
   third element = one prop (door, drawer, key). Maximum 3 faces + 1 prop.
3. **Honest expression:** use the expression the character actually has in that beat
   (Amin shocked/sad, Souad suspicious-deadpan, Hassan delighted, Taher suspicious).
   No screaming faces the episode doesn't contain, no pointing-at-nothing, no red arrows/circles
   as a default (a circle only if the prop is genuinely hard to find — it shouldn't be).
4. **Composition:** faces cropped large (head ≥40% of frame height for the lead),
   text pill top-centre in the lead/problem colour, environment plate behind, slightly
   darkened. Bottom-right corner kept clear (duration badge zone).
5. **Mobile gate:** every concept is exported at 1280×720 **and** proofed at 320×180.
   If the words or the problem don't read at 320, it fails — no exceptions.
6. **Vertical episodes:** same language recomposed 1080×1920 (pill top third, lead face
   centre, prop lower third); never a centre-crop of the landscape thumb.
7. **Series recognition:** same pill shape/position, same four-dot row available as a
   small corner mark only if it doesn't fight the duration badge — default: no logo on thumbs,
   the cast + pill *is* the brand.

## 6. Voice of packaging
Warm, spoken, a little embarrassed — like a neighbour telling you what happened.
Titles promise a recognisable problem, thumbnails show the reaction, episode pays off
with kindness. Never mock a character in packaging the episode treats with dignity.
