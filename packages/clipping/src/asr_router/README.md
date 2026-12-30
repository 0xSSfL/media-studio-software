# ASR router dev workflow (2026-12-28, development-only, no stable merge)

Owner decision: use BOTH TinyASR and fihrIA.
- `router.py`: 10s windows -> TinyLID (isolated subprocess harness; TinyASR
  GPL-3.0-or-later code+weights never linked/bundled into proprietary app).
  Silence or p<0.5 => abstain/unknown, captions=None (never invented).
  ar => TinyASR fast draft (word timestamps, monotonic checked) +
  fihrIA authority via `--fihria-cmd 'python3 fihria_authority.py {wav}'`.
  fr/en/es/unknown => Turbo fallback via `--turbo-cmd '... {wav}'`
  (command must print JSON/text; failure => external_error, captions=None).
- `fihria_authority.py`: generalized fihrIA llama-server runner (localhost only).
  Limitation: restarts server per segment (~24s wall for 10s seg incl. load);
  production would keep server warm — not done here, dev-only.
- Turbo not run in this test (no local turbo cmd wired); fallback path tested
  with failing command. Baseline WERs from trial: EP004 fihrIA 6.7 / Tiny 8.9 /
  turbo 8.9; EP001 26.3 / 26.3 / 42.1.

## Test evidence (out/*.json, authorized own fixtures)
- mixed Darija/FR/EN 30s: routes ar .859 / fr .956 / en .906 — correct per 10s.
- noisy Darija (white noise 0.3x): ar .894/.915/.718 all windows, draft
  timestamps monotonic. fihrIA authority on first 10s noisy: text close to
  reference (language prefix needs stripping), wall 23.8s incl. server load.
- codeswitch 20s: ar .833/.983 (10s windows hide 5s loanword uncertainty).
- silence 10s: abstain_silence, speech 0, no captions — no hallucination.
- overlap Darija+FR same 10s: routes fr .921 confidently — LIMITATION:
  single-label LID cannot detect overlap; overlapping speech needs diarization/
  separation before routing, flagged not solved.
- failure: turbo cmd `false` => external_error, captions None; missing harness
  => route error + fallback flagged. No invented text in any failure.
- Real stream Darija / true mixed conversation still unproven (fixtures are
  own TTS + synthetic mixes). Absolute timestamp alignment unproven.
