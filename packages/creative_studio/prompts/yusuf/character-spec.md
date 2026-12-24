# Yusuf / Mama — character spec (reusable)

Owner-approved inclusion in Repo B, 2026-12-24. Summary of the locked
design; machine-readable colours are in `cast.js` next to this file.
Provenance: `youssef-kay3awed/studio/engine/cast.js`,
`youssef-kay3awed/studio/README.md`, locked design-B decision.
No reference images, episode assets or voice IDs ship here.

## Yusuf (design B, locked)

- Young, ~24. Curly dark hair, light stubble. **Only Yusuf** gets curly
  hair and the mustard-yellow hoodie (Moroccan pattern trim), jeans,
  notebook as signature prop. Socks indoors — no outdoor shoes on the
  tapis, shoes stay at the door.
- Cast colours (`cast.js`): skin `#eebd93`, hair `#241812` curly,
  stubble `#4a3428`, hoodie `#e8a81c`, pattern `#b03a2e`,
  pants `#33527e`.
- Yusuf is inside the scene acting and talking, not a narrator outside
  it. Natural spoken Darija; hooks like «آش غادي يوقع إلا…» /
  «تخيل معايا». كدب/كيكْدب (not كذب).
- Voice: full AI voice only (owner never records), narrator voice
  "Helio" at speed 92 — voice ID from private config, never committed.
  One speaker, short line per clip.

## Mama Khadija

- Cream hijab (`#f6ead2`), turquoise caftan (`#159a92`) with gold trim,
  babouche. Skin `#f3cda6`. Clearly distinct from Yusuf and from every
  supporting character.

## Supporting cast (distinctness rule)

Supporting characters must read as different people at a glance —
different hair, outfit colour and silhouette; never clone Yusuf's
curly hair or yellow hoodie. Current configs in `cast.js`:
bald friend (round glasses, green tee), red/spiky friend, Zohra
(bun, blue caftan), Aicha (white hijab, dark-red caftan, glasses).

## Animation quality bar (from studio README)

Real moving characters only — never layered stills, pose swaps or
slideshow dressed as animation. Anticipation before big moves,
easeOut/back overshoot, squash & stretch, planted walk (phase from
distance travelled), idle breathing + blink on every character,
expression changes per beat, talk mouth synced to lines. No stiff
linear tweens.

## Gap

No single canonical Yusuf prompt pack exists yet: generation prompts
live scattered in episode notes (excluded here as episode assets).
Curate one reusable prompt pack with the owner before treating this
folder as the complete prompt source.
