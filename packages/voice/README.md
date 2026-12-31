# Voice providers — reusable, provider-neutral

Character voice synthesis for Houma and future channels. **Both
providers are maintained; neither is the single provider.** Quality was
owner-approved for both routes on 2026-12-25; selection per character
remains the owner's ear.

| Provider | Default model | Cost basis (observed 2026-12-25) | Commercial use |
|---|---|---|---|
| ElevenLabs | `eleven_v4` | 1 credit/character (historical observed rate; reverify current terms) | Verify plan terms + voice rights before publish |
| Fish Audio | `fish-audio/s3-pro:free` via OpenRouter | $0 evaluation; paid equivalent $15 / million UTF-8 bytes | **Free route: non-commercial evaluation only**; community voice provenance unverified |

Rates are configurable and are estimates only — confirm with the
provider before any generation/spend. No generation happens in this
package or its tests.

## Design

- `voice.py` — stdlib only, no network calls, no stored credentials.
  - `VoiceProvider` protocol: `estimate()`, `prepare()`,
    `synthesize(request, transport, credential)`.
  - `prepare()` returns a credential-free `PreparedRequest` plan
    (method, URL, credential header *name*, body, estimate, warnings)
    that may contain private dialogue and voice references; log only
    redacted metadata. Unit tests remain offline.
  - `synthesize()` hands the plan plus a caller-supplied credential to
    a caller-supplied transport callable; the caller owns HTTP,
    retries, redirect policy and credential retrieval (env var /
    credential store / connector surrogate).
  - Fish emotion directions use S3 `[bracket]` syntax
    (`SynthesisRequest(emotion="dry, sarcastic")`); an existing bracket
    direction in the text is not doubled.
- `character-voice-catalogue.schema.json` (`character-voice-catalogue/1`)
  + `validate_catalogue()` / `load_catalogue()` / `resolve_voice()`.
  Per character, per provider: voice reference, label, model, status
  (`candidate`/`selected`/`locked`/`retired`) and a mandatory rights
  record (`commercial_use` true/false/null-verify + basis). At most one
  selected/locked voice per character per provider. Credential fields
  and unknown fields are rejected.
- `timing-cues.schema.json` (`voice-timing-cues/1`) +
  `validate_cues()` / `cues_from_timing()` — ordered, non-overlapping
  dialogue lines with measured start/end seconds, the audio stem's
  sha256, expression, and mouth cues for a renderer (Houma/Dot).
  `mouth_cue_source` is mandatory with mouth cues
  (`forced-alignment` / `provider-timestamps` / `manual` /
  `placeholder`); placeholder movement is labelled, never passed off
  as alignment. `cues_from_timing()` consumes the entries produced by
  the separately archived production adapter; no renderer-specific integration is implied.
- `config.example.json` (`voice-config/1`) — env-var **names** only,
  per-provider defaults/rates and spend limits. Copy to a private,
  gitignored `config.json`; `validate_config()` rejects literal
  credential values.

## Boundaries

- Committed catalogues/examples carry placeholder voice references
  only (`examples/houma-cast.example.json` is an illustrative fixture). Real voice IDs live in a private,
  uncommitted catalogue; a placeholder can never be
  `selected`/`locked`, and `SynthesisRequest` refuses placeholders.
- One speaker per synthesis call; record model/settings/pace per take;
  never regenerate an approved/locked take (replace the stem and its
  timing cues together — cues carry the stem sha256).
- Normalize loudness in the mix; audition stem levels can vary significantly; measure the actual mix.

## Use

```python
import sys; sys.path.insert(0, "packages/voice")
from voice import SynthesisRequest, get_provider, load_catalogue, resolve_voice

catalogue = load_catalogue("private/houma-cast.json")   # uncommitted
entry = resolve_voice(catalogue, "houma-amin", "elevenlabs")
provider = get_provider("elevenlabs")
request = SynthesisRequest(text="أنا شبعان.", voice_ref=entry["voice_ref"],
                           character_id="houma-amin", model=entry.get("model"))
print(provider.estimate(request))   # credits, before any spend
plan = provider.prepare(request)    # credential-free but contains private text/voice reference; log only sanitized metrics
# audio = provider.synthesize(request, my_transport, credential_from_env)
```

## Tests

```bash
(cd packages/voice && python3 -m unittest discover -s tests)
```

Offline, stdlib only, fake transport. Also covered by `make test`.

## Character Voice Bible gate
Retrieve Obsidian `Knowledge/Domains/media-production/audio/Character Voice Bible.md` before dialogue. Character IDs houma-amin/souad/hassan/taher, doc-narrator. Retrieve current approved status; an example is never an owner approval.

## Native production layer (`production.py`)
Voice-first: `DialogueLine` (original text preserved) ->
`apply_pronunciation` (validated entries only, provider-specific never
leaks across Fish/ElevenLabs, proposed/rejected never applied) ->
`plan_lines` (catalogue resolution, cache key, selective regeneration:
cached lines `reuse`, changed lines only `generate`) ->
`voice_first_timeline` (shot timing from measured stem durations,
expression/reaction pauses, mouth cues labelled `placeholder` until
provider timestamps/forced alignment) -> `captions_srt`, `mix_plan`
(ffmpeg stem delays + loudnorm, music/SFX slots), `usage_ledger`
(usage/cost/licensing per line). Obsidian Character Voice Bible +
Darija pronunciation knowledge are canonical inputs; Drive holds stems.

## Measured dialogue activity (no phoneme claim)

`voice_dynamics.envelope(exact_stem_path, fps=24)` decodes local audio
with FFmpeg and returns a stem SHA-256, measured duration, per-frame
0..1 energy levels and the explicit source label
`measured_rms_not_word_or_phoneme_alignment`.
`level(cue, frame, start=voice_start_frame)` returns zero outside
the take. Use only for broad graphic aperture and gesture accents, not
an assertion of exact lip-sync. Derive precise word/phoneme cues from
validated alignment. A different recording must recompute the envelope.
Voice selection and cached takes do not establish commercial rights.

The Halwa example used already recorded takes and the existing
`production.voice_first_timeline` / usage ledger; the explicit picture
end is intentionally independent from the last spoken cue. Its separate
Fish S3 Pro free audition takes and voice IDs stay in the private
production handoff and Obsidian, never in the repository. No provider
credential is needed for this offline module or its test.

### Production plan rights and timing

`plan_lines(..., purpose="commercial")` is the conservative default. It
requires affirmative current commercial rights and rejects Fish's free
evaluation route, even for selected/locked voices and cached stems. Use
`purpose="private-evaluation"` explicitly for selected/locked evaluation
voices; the result records the purpose and does not imply release permission
or authorize provider spending. Blocked plans expose no cached stem and cannot build a voice timeline.
Cache keys include purpose, so an evaluation take cannot automatically be
promoted to a commercial take. Older keys need explicit provenance review
before rekeying; no existing approved stems are overwritten.
Measured timeline durations, pauses and cue offsets must be finite, with
positive line durations and bounded placeholder cue counts.

## Measured aperture clock and optional local audition

`cue_clock.CueClock(path, sample_fps=24)` consumes existing *measured* processed-stem envelope rows with `line`, `character`, `start`, `end`, `envelope` and `processed_sha256`. It rejects forecast, duplicate or overlapping per-character rows and non-finite/invalid samples. `speech(actor, t)` returns a half-open numeric aperture; `active(t)` identifies simultaneous lines across independent actors. The hash field is a verified-input receipt requirement, not a substitute for digest verification of actual stem bytes by upstream production. This is not phonetic lip sync or native-language listening. Recover and archive exact aligned timing and accepted stems; never invent missing values. Original validated D31 implementation SHA-256 `dedd24467ec04a046b8e8a6b8d6b39b6d8c47e960bb408039b6a136e9cf7ec23`, adapted with input guards.

[Optional VoxCPM2 local original-voice audition](../../docs/voxcpm2-local.md) is an independently guarded Linux-only fallback. It does not replace the chosen voice route or authorize regeneration, downloading weights, purchase or release.
