#!/usr/bin/env python3
"""Language routing + Darija adapter + timestamp bridge + story-state
ledger + selective overlap-rescue triggers. Integrated 2026-12-24
(sync audit Lane B) from the viral-clipping production-execution
proposal; see PROVENANCE.md. Stdlib only, portable, no
model/network/platform dependency (decides/records only; runs no ASR,
downloads nothing, publishes nothing). Real engines stay outside,
behind the adapter interface, with pinned identities in ENGINE_PINS
below and the `darija_asr` section of config.example.json.

Honesty rules encoded here (Darija integration brief, 2026-12-24):
- fihrIA is a *provisional* Darija engine; Whisper Turbo stays the
  EN/FR/other + timing/compare engine. Routing never converts Darija
  register to MSA.
- No invented word timestamps: when sequence alignment between the
  Darija text and Whisper timing is weak, timing falls back to the
  whole VAD interval at *phrase* granularity with explicit uncertainty.
- Every output carries provenance (text source, timing source,
  alignment quality, uncertainty). Unknown stays unknown.
- Overlap rescue is selective (budgeted) and never fabricates speaker
  attribution; rescued windows start as attribution="unknown".
- Story-state events require timestamped evidence; a causal link
  requires its own evidence, never "same player, therefore caused".
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field

SCHEMA_VERSION = "language-bridge/1"

# ------------------------------------------------------- pinned engines
# Demonstrated 2026-12-24 (darija-validation: 13 segments / 226.6 s;
# independent review PARTIAL). Pins are identities to verify before any
# download/run, NOT bundled assets: model weights, runtimes and venvs
# are never committed to this repo, and acquiring them needs owner
# approval. Evidence scope, honestly: synthetic EP-001 gold only
# (51 words) fihrIA WER 0.176 vs forced-ar turbo 0.314; keywords
# s2 7/8 vs 4/8, s3 6/7 vs 1/7 (silver ep6); empty output on
# pink-noise/silence probes where turbo hallucinated; Latin-script
# code-switch output. NOT established: real-Darija WER, caption
# readiness (no word timestamps/confidence), livestream/gaming/
# overlap readiness, uncontended speed/RAM, superiority over
# glossary-prompt turbo (not compared head-to-head). Known failure:
# unknown-language audio labelled "Darija" with fluent nonsense and no
# confidence to gate on -> external language gate required (routing
# above). Weights licence is clean; training-data provenance
# (~10k h public Moroccan YouTube, per card) needs a rights opinion
# before commercial dependence on the model itself.
ENGINE_PINS = {
    "fihria-darija": {
        "role": "provisional Darija (ary) understanding text; phrase timing only",
        "repo": "fihriaLab/fihrIA-ASR-0.6B-GGUF",
        "revision": "9214202587e33a5d26772567df96ab529b5e5343",
        "licence": "Apache-2.0 (weights + card; retain licence/attribution)",
        "base_model": "fihriaLab/fihrIA-ASR-0.6B (Apache-2.0, finetune of Qwen/Qwen3-ASR-0.6B)",
        "files": [
            {"name": "fihria-asr-0.6b-Q4_K_M.gguf", "bytes": 342106720,
             "sha256": "1d73087f5eb6089dd232dcd4e5678871ea1344529b462e76b9d206c1f38b2e8d"},
            {"name": "mmproj-fihria-asr-0.6b-BF16.gguf", "bytes": 378575520,
             "sha256": "2391de296c0ae41d578a3eb9f946e81c245ea52043d9edbb0cb1075e5095ef35"},
        ],
        "runtime": "llama.cpp (MIT) build >= 9199 mandatory (older builds "
                   "silently produce wrong words); validated b13687; "
                   "localhost-only server or one-shot mtmd-cli; local "
                   "paths only, zero-network inference",
        "settings": "--jinja -c 8192 --temp 0 -n 512, f16 KV, BF16 mmproj, "
                    "prompt ' ' (single space), 30 s chunking, VAD gating",
        "limits": ["no word timestamps", "no confidence/language probability",
                   "provisional until held-out/human-gold validation",
                   "peak RSS ~2.2 GB observed under contention (uncontended unmeasured)"],
    },
    "silero-vad": {
        "role": "speech segmentation / hallucination gate before ASR",
        "repo": "snakers4/silero-vad",
        "revision": "v6.2.3 (commit 5cd7945676eb32225748052e2e6a0580e4686a08)",
        "licence": "MIT",
        "files": [
            {"name": "silero_vad.onnx",
             "sha256": "1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174c65279d8788e3"},
        ],
        "runtime": "onnxruntime pinned 1.28.0 in the VAD venv with "
                   "ORT_DISABLE_TELEMETRY=1 forced (not setdefault); "
                   "ONNX only, never TorchScript .jit/pickle",
        "limits": ["0 false positives on noise/silence probes, coverage "
                   "78-98%, RTF ~0.01, ~66 MB RSS on the validation set; "
                   "no boundary-F1 claim"],
    },
    "whisper-turbo": {
        "role": "EN/FR/MSA/other text + word timing/uncertainty + compare arm",
        "runtime": "faster-whisper (MIT) via asr.py; model dir is a "
                   "parameter, weights never bundled; verify the chosen "
                   "model's licence before commercial use",
        "limits": ["forced-ar Darija MSA-ises and hallucinates on noise; "
                   "use auto-detect + language-probability gate, re-route "
                   "Darija segments instead of captioning them directly"],
    },
}


def engine_pin(engine_id: str) -> dict:
    """Return the pinned identity record for an engine (KeyError if unknown)."""
    return ENGINE_PINS[engine_id]

# ---------------------------------------------------------------- routing
# Language keys are normalised: ary / ar-MA / darija -> "ary" (Moroccan
# Darija); ar / ar-MSA -> "ar" (MSA/other Arabic). They are NOT merged:
# Darija routed as generic Arabic is exactly the failure this prevents.
_LANG_ALIASES = {
    "ary": "ary", "ar-ma": "ary", "darija": "ary", "moroccan": "ary",
    "ar": "ar", "ar-msa": "ar", "msa": "ar",
    "fr": "fr", "en": "en", "es": "es",
}
WHISPER_LANGS = {"ar", "fr", "en", "es"}  # hint passed to Whisper Turbo


def normalise_lang(code: str) -> str:
    return _LANG_ALIASES.get(str(code).strip().lower(), str(code).strip().lower())


@dataclass
class RouteDecision:
    engine: str            # fihria-darija | whisper-turbo | dual-compare
    language: str          # normalised primary language ("unknown" ok)
    language_hint: str | None   # hint for Whisper, None = auto-detect
    code_switch: bool
    confidence: float      # top language probability, 0..1 (0 = unknown)
    preserve_register: bool     # True for Darija: never MSA-convert
    compare_with: str | None    # second engine to cross-check, if any
    reasons: list = field(default_factory=list)


def route_segment(lang_probs: dict | None, *, darija_threshold=0.50,
                  switch_margin=0.20, switch_floor=0.25,
                  min_confidence=0.35) -> RouteDecision:
    """Route one VAD/ASR segment by language probabilities.

    lang_probs: {code: prob} from any LID/ASR pass, or None/empty when
    unknown. Probabilities need not sum to 1; they are used as given.
    """
    probs: dict[str, float] = {}
    for code, p in (lang_probs or {}).items():
        if isinstance(p, (int, float)) and p > 0:
            k = normalise_lang(code)
            probs[k] = max(probs.get(k, 0.0), float(p))
    if not probs:
        return RouteDecision("whisper-turbo", "unknown", None, False, 0.0,
                             False, None,
                             ["no language evidence: Whisper auto-detect, "
                              "result must be re-routed before captioning"])
    ranked = sorted(probs.items(), key=lambda kv: -kv[1])
    top, top_p = ranked[0]
    second, second_p = ranked[1] if len(ranked) > 1 else (None, 0.0)
    code_switch = bool(second and second_p >= switch_floor
                       and top_p - second_p <= switch_margin)
    if top_p < min_confidence and not code_switch:
        return RouteDecision("dual-compare", top, None, False, top_p,
                             top == "ary", "whisper-turbo",
                             [f"top language {top} only {top_p:.2f}: "
                              "compare engines, do not trust either alone"])
    if code_switch:
        engines = "dual-compare"
        return RouteDecision(engines, top, None, True, top_p,
                             "ary" in (top, second),
                             "whisper-turbo" if top == "ary" else "fihria-darija",
                             [f"code-switch {top} {top_p:.2f} / {second} "
                              f"{second_p:.2f}: run both, bridge timing, "
                              "keep original register per phrase"])
    if top == "ary" and top_p >= darija_threshold:
        return RouteDecision("fihria-darija", "ary", None, False, top_p,
                             True, "whisper-turbo",
                             ["Darija: fihrIA provisional text, Whisper "
                              "Turbo for timing/compare only"])
    hint = top if top in WHISPER_LANGS else None
    return RouteDecision("whisper-turbo", top, hint, False, top_p, False,
                         None, [f"{top}: Whisper Turbo"
                                + (f" hint={hint}" if hint else " auto")])

# ------------------------------------------------------- Darija adapter
@dataclass
class AdapterCapabilities:
    adapter_id: str
    languages: tuple = ("ary",)
    word_timestamps: bool = False   # fihrIA: none known -> phrase timing
    confidence: bool = False
    provisional: bool = True        # until held-out validation passes


# Reference capability record; verify against the pinned build at
# integration time, do not treat this as a measured claim.
FIHRIA_CAPABILITIES = AdapterCapabilities("fihria-darija")


class DarijaAdapter:
    """Interface a real Darija ASR adapter must implement.

    transcribe(wav_path, intervals) -> [{start,end,text, ...}] where
    start/end are the VAD interval bounds echoed back (phrase level),
    text is verbatim register (no MSA conversion, no glossary blind
    replacement). Implementations live outside this proposal module so
    the engine stays replaceable.
    """
    capabilities = FIHRIA_CAPABILITIES

    def transcribe(self, wav_path, intervals):  # pragma: no cover
        raise NotImplementedError


def normalise_adapter_output(raw_segments, caps: AdapterCapabilities,
                             intervals=None):
    """Validate + provenance-stamp adapter output. Returns (segments, errors).

    Word timestamps/confidence the adapter does not claim are stripped
    and flagged, never silently trusted. Segments outside every VAD
    interval (when intervals given) are errors, not silently kept.
    """
    out, errors = [], []
    for i, seg in enumerate(raw_segments or []):
        text = (seg.get("text") or "").strip()
        start, end = seg.get("start"), seg.get("end")
        if not text:
            errors.append(f"segment {i}: empty text"); continue
        if not (isinstance(start, (int, float)) and isinstance(end, (int, float))
                and end > start >= 0):
            errors.append(f"segment {i}: bad bounds {start!r}..{end!r}"); continue
        if intervals and not any(start >= a - 0.05 and end <= b + 0.05
                                 for a, b in intervals):
            errors.append(f"segment {i}: outside VAD intervals"); continue
        flags = []
        words = seg.get("words")
        if words and not caps.word_timestamps:
            flags.append("word_timestamps_stripped:not_claimed_by_adapter")
            words = None
        conf = seg.get("confidence")
        if conf is not None and not caps.confidence:
            flags.append("confidence_stripped:not_claimed_by_adapter")
            conf = None
        out.append({"start": float(start), "end": float(end), "text": text,
                    "words": words, "confidence": conf,
                    "provenance": {"text_source": caps.adapter_id,
                                   "provisional": caps.provisional,
                                   "flags": flags}})
    return out, errors

# ------------------------------------------------------- timestamp bridge
_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")  # harakat + tatweel
_PUNCT = re.compile(r"[^\w\s\u0600-\u06ff]", re.UNICODE)


def _align_tokens(text: str) -> list:
    """Normalisation for ALIGNMENT ONLY. Display text is never mutated."""
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = _PUNCT.sub(" ", _DIACRITICS.sub("", t))
    return t.split()


def bridge_phrase(text, vad_interval, whisper_words, *,
                  min_ratio=0.45, text_source="fihria-darija"):
    """Give one Darija phrase honest timing.

    whisper_words: [{w,s,e}] from Whisper Turbo over the same interval.
    Sequence-aligns normalised tokens; on a good match the phrase bounds
    come from the matched Whisper words (timing_source=whisper-aligned).
    On a weak/no match: PHRASE FALLBACK — bounds are the whole VAD
    interval, granularity="phrase", uncertainty="high", and
    word_timestamps is None. Word times are never interpolated/invented.
    """
    a, b = float(vad_interval[0]), float(vad_interval[1])
    base = {"text": text, "word_timestamps": None,
            "provenance": {"text_source": text_source,
                           "vad_interval": [a, b]}}
    words = [w for w in (whisper_words or [])
             if isinstance(w.get("s"), (int, float))
             and isinstance(w.get("e"), (int, float)) and w["e"] > w["s"]]
    src = _align_tokens(text)
    dst = [tok for w in words for tok in _align_tokens(w.get("w", ""))]
    if not src or not dst or not words:
        return {**base, "start": a, "end": b, "granularity": "phrase",
                "timing_source": "vad-interval-fallback",
                "alignment_ratio": 0.0, "uncertainty": "high"}
    sm = difflib.SequenceMatcher(a=src, b=dst, autojunk=False)
    ratio = sm.ratio()
    matched = [j for tag, i1, i2, j1, j2 in sm.get_opcodes()
               if tag == "equal" for j in range(j1, j2)]
    if ratio < min_ratio or not matched:
        return {**base, "start": a, "end": b, "granularity": "phrase",
                "timing_source": "vad-interval-fallback",
                "alignment_ratio": round(ratio, 3), "uncertainty": "high"}
    # dst token index -> whisper word index (tokens per word may vary)
    owner, idx = [], 0
    for wi, w in enumerate(words):
        n = len(_align_tokens(w.get("w", "")))
        owner += [wi] * n
    hit = [words[owner[j]] for j in matched if j < len(owner)]
    start = max(a, min(w["s"] for w in hit))
    end = min(b, max(w["e"] for w in hit))
    if end <= start:  # degenerate match: fall back, do not fake bounds
        return {**base, "start": a, "end": b, "granularity": "phrase",
                "timing_source": "vad-interval-fallback",
                "alignment_ratio": round(ratio, 3), "uncertainty": "high"}
    return {**base, "start": round(start, 3), "end": round(end, 3),
            "granularity": "phrase", "timing_source": "whisper-aligned",
            "alignment_ratio": round(ratio, 3),
            "uncertainty": "medium" if ratio < 0.75 else "low"}

# ---------------------------------------------------- story-state ledger
ENTITY_KINDS = {"person", "team", "location", "object", "account"}
EVENT_KINDS = {"objective", "promise", "challenge", "conflict", "alliance",
               "betrayal", "money", "loot", "inventory", "game_state",
               "failure", "success", "relationship", "other"}
THREAD_STATUSES = {"unresolved", "resolved", "abandoned"}

LEDGER_SCHEMA = {
    "$schema": "story-state-ledger/1 (via " + SCHEMA_VERSION + ")",
    "type": "object", "required": ["source_id", "entities", "events", "threads"],
    "entities": "[{id, kind: person|team|location|object|account, name, "
                "aliases[]}]",
    "events": "[{id, kind: objective|promise|challenge|conflict|alliance|"
              "betrayal|money|loot|inventory|game_state|failure|success|"
              "relationship|other, summary, entity_ids[], t_start, t_end, "
              "evidence: [{t_start,t_end,ref,kind}], amount?, currency?, "
              "caused_by?: {event_id, evidence[]}}]",
    "threads": "[{id, title, status: unresolved|resolved|abandoned, "
               "opened_by_event, closed_by_event?}]",
    "rules": ["every event needs >=1 timestamped evidence item with a ref",
              "caused_by needs its own evidence; same entity alone is "
              "not causation",
              "money events need numeric amount + currency",
              "entity_ids / thread event refs must exist"],
}


def validate_ledger(ledger: dict) -> list:
    """Return a list of errors ([] = valid). Pure, no I/O."""
    errs = []
    if not isinstance(ledger, dict):
        return ["ledger is not an object"]
    for key in ("source_id", "entities", "events", "threads"):
        if key not in ledger:
            errs.append(f"missing {key}")
    entities = {e.get("id"): e for e in ledger.get("entities", []) if e.get("id")}
    for e in ledger.get("entities", []):
        if e.get("kind") not in ENTITY_KINDS:
            errs.append(f"entity {e.get('id')}: bad kind {e.get('kind')!r}")
        if not e.get("name"):
            errs.append(f"entity {e.get('id')}: missing name")
    event_ids = set()
    for ev in ledger.get("events", []):
        eid = ev.get("id"); event_ids.add(eid)
        if ev.get("kind") not in EVENT_KINDS:
            errs.append(f"event {eid}: bad kind {ev.get('kind')!r}")
        ts, te = ev.get("t_start"), ev.get("t_end")
        if not (isinstance(ts, (int, float)) and isinstance(te, (int, float))
                and te >= ts >= 0):
            errs.append(f"event {eid}: bad time bounds")
        for ref in ev.get("entity_ids", []):
            if ref not in entities:
                errs.append(f"event {eid}: unknown entity {ref!r}")
        evd = ev.get("evidence") or []
        if not evd:
            errs.append(f"event {eid}: no evidence (timestamped ref required)")
        for item in evd:
            if not item.get("ref") or not isinstance(item.get("t_start"), (int, float)):
                errs.append(f"event {eid}: evidence item missing ref/t_start")
        if ev.get("kind") == "money":
            if not isinstance(ev.get("amount"), (int, float)) or not ev.get("currency"):
                errs.append(f"event {eid}: money needs amount + currency")
        cause = ev.get("caused_by")
        if cause:
            if not (cause.get("evidence")):
                errs.append(f"event {eid}: caused_by without its own evidence "
                            "(same player alone is not causation)")
    for ev in ledger.get("events", []):
        cause = ev.get("caused_by") or {}
        if cause.get("event_id") and cause["event_id"] not in event_ids:
            errs.append(f"event {ev.get('id')}: caused_by unknown event "
                        f"{cause['event_id']!r}")
    for th in ledger.get("threads", []):
        if th.get("status") not in THREAD_STATUSES:
            errs.append(f"thread {th.get('id')}: bad status")
        if th.get("opened_by_event") not in event_ids:
            errs.append(f"thread {th.get('id')}: opened_by_event unknown")
        if th.get("status") == "resolved" and \
                th.get("closed_by_event") not in event_ids:
            errs.append(f"thread {th.get('id')}: resolved without "
                        "closed_by_event")
    return errs

# ------------------------------------------- selective overlap rescue
@dataclass
class RescueDecision:
    trigger: bool
    score: float
    reasons: list
    plan: dict          # context expansion + tools, only if trigger
    attribution: str = "unknown"   # never fabricated pre-rescue


def rescue_decision(window: dict, *, threshold=0.55) -> RescueDecision:
    """Decide if one window earns expensive overlap rescue.

    window keys (all optional, missing = no signal, not zero-truth):
    start,end, overlap_ratio 0..1, active_speakers int,
    disagreement 0..1 (1 = engines fully disagree), mean_confidence
    0..1, importance 0..1 (candidate/story value), in_story_thread bool.
    """
    reasons, score = [], 0.0
    overlap = window.get("overlap_ratio") or 0.0
    speakers = window.get("active_speakers") or 0
    disagree = window.get("disagreement") or 0.0
    conf = window.get("mean_confidence")
    importance = window.get("importance") or 0.0
    if overlap >= 0.15:
        score += 0.30; reasons.append(f"overlap_ratio {overlap:.2f}")
    if speakers >= 2:
        score += 0.20; reasons.append(f"{speakers} active speakers")
    if disagree >= 0.40:
        score += 0.25; reasons.append(f"engine disagreement {disagree:.2f}")
    if conf is not None and conf < 0.50:
        score += 0.15; reasons.append(f"low confidence {conf:.2f}")
    if importance >= 0.60 or window.get("in_story_thread"):
        score += 0.20; reasons.append("editorially important / story thread")
    # Rescue is for important windows: a messy but worthless window and
    # a clean important window both stay unrescued.
    trigger = score >= threshold and importance >= 0.30
    if score >= threshold and importance < 0.30:
        reasons.append("not rescued: low editorial importance (budget)")
    plan = {}
    if trigger:
        s, e = float(window.get("start", 0)), float(window.get("end", 0))
        plan = {"context_start": max(0.0, s - 5.0), "context_end": e + 5.0,
                "steps": ["expand_context", "diarize",
                          "separate_only_if_diarization_shows_overlap",
                          "retranscribe_per_speaker", "compare_with_original",
                          "record_uncertainty"],
                "attribution_until_verified": "unknown"}
    return RescueDecision(trigger, round(min(score, 1.0), 3), reasons, plan)


def select_rescue_windows(windows, *, max_windows=8, max_seconds=240.0):
    """Rank triggered windows by score*importance under a hard budget.

    Returns (selected, skipped_with_reason). Budget exhaustion is
    reported, never silently dropped.
    """
    scored = []
    for w in windows or []:
        d = rescue_decision(w)
        if d.trigger:
            scored.append((d.score * (0.3 + (w.get("importance") or 0)),
                           w, d))
    scored.sort(key=lambda x: -x[0])
    selected, skipped, used = [], [], 0.0
    for _, w, d in scored:
        dur = max(0.0, float(w.get("end", 0)) - float(w.get("start", 0)))
        if len(selected) >= max_windows or used + dur > max_seconds:
            skipped.append({"window": w, "reason": "rescue budget exhausted",
                            "score": d.score})
        else:
            selected.append({"window": w, "decision": d}); used += dur
    return selected, skipped
