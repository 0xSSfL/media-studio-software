# Houma — media-studio-software integration notes

Notes only — **no code changed, nothing committed** (G0; owner approves repo changes).
Repo: `~/workspace/projects/software-foundation/media-studio-software` (private).

## Where Houma fits
| Repo package | Houma use |
|---|---|
| `packages/channel_profiles/` | One proposed profile: `channel-profile.houma.proposed.json` in this folder (status `proposed`, validated against `channel-profile/1`). Move to `examples/` only on owner approval; it contains references only, no assets/credentials. |
| `packages/creative_studio/` | Episode production workflow: script → scratch voice → animation → QA gates. Houma cast/plate manifests stay in the project/Dropbox; repo holds schemas/prompts/config refs, not private assets. |
| `packages/media_intelligence/` | Deterministic QA measurements on renders (loudness, silence, freeze, captions) feeding the defect register; interpretation stays with agents/owner. |
| `packages/clipping/` | Not used by Houma (original animation). Shared only via channel-profile economics/feedback shape. |
| GIE (companion repo) | Outcome rows after publishing (views/retention per title-thumb pair); profile references it, doesn't embed state. |

## Brand tokens as config
- `brand-tokens.json` (this folder) is the source for palette/type/thumbnail rules.
  Proposed repo home if adopted: `packages/creative_studio/registries/houma-brand-tokens.json`
  with a schema-version field; renderer (`build_branding.py` pattern) reads tokens instead
  of hardcoding hex/font paths. Font paths must become config (system Noto here ≠ everywhere).
- Thumbnail renderer generalisation (only when EP3 needs it — production-driven):
  `creative_studio` CLI `thumb --tokens … --concept a|b|c --text … --faces …` emitting
  1280×720 + 1080×1920 + 320×180 proof + alt-text stub, JSON result envelope.
  Keep Pillow; no new dependency. Arabic shaping requires libraqm — check at startup, fail loud.
- Economics: `economics-template.csv` columns map 1:1 to a future JSONL ledger
  (`episode, phase, owner_min, agent_min, agent_tokens, cpu_min, cash…`); renderer/QA tools
  append their own rows (cpu_min, evidence_ref) so GAPs shrink automatically.

## Boundaries
- No voice IDs, credentials, private assets or operational state in the repo (profile contract).
- ElevenLabs stays a replaceable adapter behind the voice-module placeholders in scripts.
- Platform independence: tokens/profile/ledger are plain JSON/CSV any agent can read cold.
