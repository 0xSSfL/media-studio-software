#!/usr/bin/env python3
"""Provider-neutral voice synthesis contracts and adapters (stdlib only).

Two maintained providers, neither is the single source of truth:

- ElevenLabs (default model ``eleven_v4``). A1 auditions 2026-12-25
  observed exactly 1 credit per character; the rate is configurable and
  must be re-estimated with the provider before any spend.
- Fish Audio ``s3-pro``. The free evaluation route is OpenRouter
  ``fish-audio/s3-pro:free`` and is NON-COMMERCIAL evaluation only
  (community library voice provenance/licence unverified). The paid
  equivalent observed 2026-12-25 was USD 15 per million UTF-8 bytes;
  commercial use then still depends on plan terms and voice rights.

This module never stores credentials and makes no network calls itself.
``prepare()`` returns a credential-free request plan (contains private script/voice references);
``synthesize()`` hands that plan plus a caller-supplied credential to a
caller-supplied transport callable, which owns the actual HTTP call.
Tests therefore run offline with a fake transport.

Character voices live in a JSON catalogue (see
``character-voice-catalogue.schema.json``); committed catalogues carry
placeholder voice references only -- real voice IDs belong in a private,
uncommitted catalogue/config. Timing/lip-sync cues for renderers such
as Houma/Dot follow ``timing-cues.schema.json`` and always declare their
source, so placeholder mouth movement is never passed off as alignment.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Protocol

# ---------------------------------------------------------------- requests

@dataclass(frozen=True)
class SynthesisRequest:
    text: str
    voice_ref: str                 # provider voice id / reference_id
    character_id: str = ""
    model: Optional[str] = None    # None -> provider default
    language: str = "ar-MA"
    emotion: Optional[str] = None  # e.g. "dry, sarcastic" (Fish brackets)
    settings: dict = field(default_factory=dict)  # provider voice settings
    output_format: str = "mp3"

    def __post_init__(self):
        if not self.text.strip():
            raise ValueError("text must be non-empty")
        if not self.voice_ref.strip():
            raise ValueError("voice_ref must be non-empty")
        if self.voice_ref.startswith("<"):
            raise ValueError("voice_ref is a placeholder; supply the real "
                             "reference from a private catalogue/config")


@dataclass(frozen=True)
class CostEstimate:
    provider: str
    model: str
    characters: int
    utf8_bytes: int
    credits: Optional[float]       # None when the provider bills in USD
    amount_usd: Optional[float]    # None when unknown / credits-only
    commercial_use: Optional[bool]  # None = verify plan terms + voice rights
    notes: tuple = ()


@dataclass(frozen=True)
class PreparedRequest:
    """Credential-free plan: contains private script and voice reference.
    Log only explicitly redacted metadata, never the whole request.
    """
    provider: str
    model: str
    method: str
    url: str
    credential_header: str         # header NAME only, never a value
    body: dict
    estimate: CostEstimate
    warnings: tuple = ()


# Transport contract: (prepared, credential) -> audio bytes. The caller
# owns HTTP, retries, redirect policy and credential retrieval.
Transport = Callable[[PreparedRequest, str], bytes]


class VoiceProvider(Protocol):
    name: str
    default_model: str

    def estimate(self, request: SynthesisRequest) -> CostEstimate: ...
    def prepare(self, request: SynthesisRequest) -> PreparedRequest: ...
    def synthesize(self, request: SynthesisRequest, transport: Transport,
                   credential: str) -> bytes: ...


class _BaseProvider:
    name = "base"
    default_model = ""

    def synthesize(self, request, transport, credential):
        if not credential:
            raise ValueError("credential must be supplied by the caller "
                             "(env var / credential store), never committed")
        return transport(self.prepare(request), credential)


# -------------------------------------------------------------- ElevenLabs

class ElevenLabsProvider(_BaseProvider):
    """ElevenLabs text-to-speech adapter (default model eleven_v4)."""
    name = "elevenlabs"
    default_model = "eleven_v4"

    def __init__(self, base_url="https://api.elevenlabs.io",
                 credits_per_character=1.0, usd_per_credit=None):
        # 1.0 credit/char is the rate observed in the 2026-12-25 A1
        # auditions (36 chars = 36 credits); re-verify before spending.
        self.base_url = base_url.rstrip("/")
        self.credits_per_character = credits_per_character
        self.usd_per_credit = usd_per_credit

    def estimate(self, request):
        chars = len(request.text)
        credits = chars * self.credits_per_character
        return CostEstimate(
            provider=self.name, model=request.model or self.default_model,
            characters=chars, utf8_bytes=len(request.text.encode("utf-8")),
            credits=credits,
            amount_usd=(credits * self.usd_per_credit
                        if self.usd_per_credit is not None else None),
            commercial_use=None,
            notes=("estimate only; confirm with provider before generation",
                   "commercial use depends on plan terms and voice rights"))

    def prepare(self, request):
        model = request.model or self.default_model
        body = {"text": request.text, "model_id": model}
        if request.settings:
            body["voice_settings"] = dict(request.settings)
        return PreparedRequest(
            provider=self.name, model=model, method="POST",
            url=f"{self.base_url}/v1/text-to-speech/{request.voice_ref}",
            credential_header="xi-api-key", body=body,
            estimate=self.estimate(request))


# ---------------------------------------------------------------- Fish

class FishAudioProvider(_BaseProvider):
    """Fish Audio s3-pro adapter.

    Default route is the free OpenRouter evaluation model
    ``fish-audio/s3-pro:free``: NON-COMMERCIAL evaluation only. Pass
    ``model="fish-audio/s3-pro"`` for the paid route (same request
    shape); commercial use then still requires plan/voice-rights checks.
    Emotion directions use Fish S3 ``[bracket]`` syntax.
    """
    name = "fish-audio"
    default_model = "fish-audio/s3-pro:free"
    FREE_MODEL = "fish-audio/s3-pro:free"
    # Paid equivalent observed 2026-12-25 on the official pricing page.
    PAID_USD_PER_MILLION_UTF8_BYTES = 15.0

    def __init__(self, base_url="https://openrouter.ai",
                 usd_per_million_utf8_bytes=PAID_USD_PER_MILLION_UTF8_BYTES):
        self.base_url = base_url.rstrip("/")
        self.usd_per_million_utf8_bytes = usd_per_million_utf8_bytes

    def _is_free(self, model):
        return model == self.FREE_MODEL or model.endswith(":free")

    def estimate(self, request):
        model = request.model or self.default_model
        nbytes = len(self._spoken_text(request).encode("utf-8"))
        paid_usd = nbytes / 1_000_000 * self.usd_per_million_utf8_bytes
        if self._is_free(model):
            return CostEstimate(
                provider=self.name, model=model,
                characters=len(request.text), utf8_bytes=nbytes,
                credits=None, amount_usd=0.0, commercial_use=False,
                notes=("free evaluation route: NON-COMMERCIAL use only",
                       "community voice provenance/licence unverified",
                       f"paid equivalent approx USD {paid_usd:.6f}"))
        return CostEstimate(
            provider=self.name, model=model,
            characters=len(request.text), utf8_bytes=nbytes,
            credits=None, amount_usd=paid_usd, commercial_use=None,
            notes=("commercial use depends on plan terms and voice rights",))

    @staticmethod
    def _spoken_text(request):
        text = request.text
        if request.emotion and not text.lstrip().startswith("["):
            return f"[{request.emotion}] {text}"
        return text

    def prepare(self, request):
        model = request.model or self.default_model
        estimate = self.estimate(request)
        warnings = ()
        if estimate.commercial_use is False:
            warnings = ("NON-COMMERCIAL evaluation only: do not publish "
                        "or use commercially",)
        return PreparedRequest(
            provider=self.name, model=model, method="POST",
            url=f"{self.base_url}/api/v1/audio/speech",
            credential_header="Authorization",
            body={"model": model, "input": self._spoken_text(request),
                  "voice": request.voice_ref,
                  "response_format": request.output_format},
            estimate=estimate, warnings=warnings)


PROVIDERS = {"elevenlabs": ElevenLabsProvider, "fish-audio": FishAudioProvider}


def get_provider(name, **kwargs):
    if name not in PROVIDERS:
        raise ValueError(f"unknown voice provider {name!r}; "
                         f"known: {sorted(PROVIDERS)}")
    return PROVIDERS[name](**kwargs)


# ------------------------------------------------------- character catalogue

CATALOGUE_SCHEMA = "character-voice-catalogue/1"
_CHARACTER_ID = re.compile(r"^[a-z][a-z0-9_-]*$")
_STATUSES = {"candidate", "selected", "locked", "retired"}
_CATALOGUE_TOP = {"schema_version", "catalogue_id", "characters", "notes"}
_CHARACTER_FIELDS = {"character_id", "display_name", "language",
                     "role_notes", "voices"}
_VOICE_FIELDS = {"provider", "voice_ref", "voice_label", "model",
                 "status", "rights", "settings", "notes"}
_RIGHTS_FIELDS = {"commercial_use", "basis"}
_SECRET_FIELD = re.compile(r"(?i)(api[_-]?key|secret|password|token|credential)")


def _unknown(errors, obj, allowed, path):
    for key in obj:
        if key not in allowed and _SECRET_FIELD.search(key):
            errors.append(f"{path}.{key}: credential fields are forbidden; "
                          "reference an env var name in config instead")
        elif key not in allowed:
            errors.append(f"{path}.{key}: unknown field")


def validate_catalogue(catalogue):
    """Return a list of validation errors ([] means valid)."""
    errors = []
    if not isinstance(catalogue, dict):
        return ["catalogue: JSON object required"]
    _unknown(errors, catalogue, _CATALOGUE_TOP, "catalogue")
    if catalogue.get("schema_version") != CATALOGUE_SCHEMA:
        errors.append(f"catalogue.schema_version: must be {CATALOGUE_SCHEMA!r}")
    if not str(catalogue.get("catalogue_id", "")).strip():
        errors.append("catalogue.catalogue_id: non-empty string required")
    characters = catalogue.get("characters")
    if not isinstance(characters, list) or not characters:
        errors.append("catalogue.characters: non-empty list required")
        return errors
    seen_characters = set()
    for i, char in enumerate(characters):
        path = f"characters[{i}]"
        if not isinstance(char, dict):
            errors.append(f"{path}: object required")
            continue
        _unknown(errors, char, _CHARACTER_FIELDS, path)
        cid = char.get("character_id", "")
        if not _CHARACTER_ID.match(str(cid)):
            errors.append(f"{path}.character_id: lowercase slug required")
        elif cid in seen_characters:
            errors.append(f"{path}.character_id: duplicate {cid!r}")
        seen_characters.add(cid)
        voices = char.get("voices")
        if not isinstance(voices, list) or not voices:
            errors.append(f"{path}.voices: non-empty list required")
            continue
        selected = {}
        seen_voices = set()
        for j, voice in enumerate(voices):
            vpath = f"{path}.voices[{j}]"
            if not isinstance(voice, dict):
                errors.append(f"{vpath}: object required")
                continue
            _unknown(errors, voice, _VOICE_FIELDS, vpath)
            provider = voice.get("provider")
            if provider not in PROVIDERS:
                errors.append(f"{vpath}.provider: must be one of "
                              f"{sorted(PROVIDERS)}")
            status = voice.get("status")
            if status not in _STATUSES:
                errors.append(f"{vpath}.status: must be one of "
                              f"{sorted(_STATUSES)}")
            ref = str(voice.get("voice_ref", ""))
            if not ref.strip():
                errors.append(f"{vpath}.voice_ref: non-empty string required")
            if status in ("selected", "locked") and ref.startswith("<"):
                errors.append(f"{vpath}.voice_ref: placeholder cannot be "
                              f"{status}; real refs live in a private "
                              "uncommitted catalogue")
            if (provider, ref) in seen_voices:
                errors.append(f"{vpath}: duplicate provider/voice_ref")
            seen_voices.add((provider, ref))
            if status in ("selected", "locked"):
                if provider in selected:
                    errors.append(f"{path}: more than one selected/locked "
                                  f"voice for provider {provider!r}")
                selected[provider] = voice
            rights = voice.get("rights")
            if not isinstance(rights, dict):
                errors.append(f"{vpath}.rights: object required "
                              "(commercial_use + basis)")
            else:
                _unknown(errors, rights, _RIGHTS_FIELDS, f"{vpath}.rights")
                if rights.get("commercial_use") is not None and type(rights.get("commercial_use")) is not bool:
                    errors.append(f"{vpath}.rights.commercial_use: "
                                  "true, false or null (verify) required")
                if not str(rights.get("basis", "")).strip():
                    errors.append(f"{vpath}.rights.basis: non-empty string "
                                  "required (why this rights status)")
    return errors


def load_catalogue(path):
    catalogue = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = validate_catalogue(catalogue)
    if errors:
        raise ValueError("invalid character voice catalogue:\n- "
                         + "\n- ".join(errors))
    return catalogue


def resolve_voice(catalogue, character_id, provider):
    """Selected/locked voice entry for a character on one provider."""
    for char in catalogue.get("characters", []):
        if char.get("character_id") != character_id:
            continue
        for voice in char.get("voices", []):
            if (voice.get("provider") == provider
                    and voice.get("status") in ("selected", "locked")):
                return voice
        raise ValueError(f"no selected/locked {provider} voice for "
                         f"character {character_id!r}")
    raise ValueError(f"unknown character {character_id!r}")


# ------------------------------------------------------------------- config

_CONFIG_TOP = {"schema_version", "providers", "limits", "notes"}
_PROVIDER_CONFIG = {"credential_env", "default_model", "base_url",
                    "credits_per_character", "usd_per_million_utf8_bytes"}
_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")


def validate_config(config):
    """Config carries env-var NAMES only, never credential values."""
    errors = []
    if not isinstance(config, dict):
        return ["config: JSON object required"]
    _unknown(errors, config, _CONFIG_TOP, "config")
    if config.get("schema_version") != "voice-config/1":
        errors.append("config.schema_version: must be 'voice-config/1'")
    providers = config.get("providers")
    if not isinstance(providers, dict) or not providers:
        errors.append("config.providers: non-empty object required")
        providers = {}
    for name, cfg in providers.items():
        path = f"providers.{name}"
        if name not in PROVIDERS:
            errors.append(f"{path}: unknown provider")
            continue
        if not isinstance(cfg, dict):
            errors.append(f"{path}: object required")
            continue
        _unknown(errors, cfg, _PROVIDER_CONFIG, path)
        env = cfg.get("credential_env", "")
        if not _ENV_NAME.match(str(env)):
            errors.append(f"{path}.credential_env: UPPER_SNAKE env var "
                          "NAME required, never a credential value")
    limits = config.get("limits", {})
    if not isinstance(limits, dict):
        errors.append("config.limits: object required")
    else:
        for key, value in limits.items():
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                errors.append(f"limits.{key}: finite non-negative number required")
    return errors


# --------------------------------------------------------- timing / lip-sync

CUES_SCHEMA = "voice-timing-cues/1"
MOUTH_SHAPES = {"rest", "closed", "open", "wide", "round", "teeth", "smile"}
CUE_SOURCES = {"forced-alignment", "provider-timestamps", "manual",
               "placeholder"}


def validate_cues(doc):
    """Validate a voice-timing-cues/1 document for a renderer (Dot)."""
    errors = []
    if not isinstance(doc, dict):
        return ["cues: JSON object required"]
    if doc.get("schema_version") != CUES_SCHEMA:
        errors.append(f"cues.schema_version: must be {CUES_SCHEMA!r}")
    lines = doc.get("lines")
    if not isinstance(lines, list) or not lines:
        errors.append("cues.lines: non-empty list required")
        return errors
    prev_end = 0.0
    seen = set()
    for i, line in enumerate(lines):
        path = f"lines[{i}]"
        if not isinstance(line, dict):
            errors.append(f"{path}: object required")
            continue
        lid = line.get("line_id", "")
        if not str(lid).strip() or lid in seen:
            errors.append(f"{path}.line_id: unique non-empty id required")
        seen.add(lid)
        start, end = line.get("start_seconds"), line.get("end_seconds")
        if (type(start) not in (int,float) or type(end) not in (int,float)
                or not math.isfinite(start) or not math.isfinite(end) or start<0):
            errors.append(f"{path}: finite numeric start_seconds/end_seconds required")
            continue
        if start < prev_end:
            errors.append(f"{path}: starts before previous line ends "
                          "(lines must be ordered, non-overlapping)")
        if end <= start:
            errors.append(f"{path}: end_seconds must exceed start_seconds")
        prev_end = max(prev_end, end)
        if not str(line.get("character_id", "")).strip():
            errors.append(f"{path}.character_id: required")
        mouth = line.get("mouth_cues", [])
        if mouth:
            if line.get("mouth_cue_source") not in CUE_SOURCES:
                errors.append(f"{path}.mouth_cue_source: must be one of "
                              f"{sorted(CUE_SOURCES)} when mouth_cues present")
            last = None
            for k, cue in enumerate(mouth):
                cpath = f"{path}.mouth_cues[{k}]"
                offset = cue.get("offset_seconds") if isinstance(cue, dict) else None
                if type(offset) not in (int,float) or not math.isfinite(offset):
                    errors.append(f"{cpath}.offset_seconds: number required")
                    continue
                if not -1e-6 <= offset <= (end - start) + 1e-6:
                    errors.append(f"{cpath}.offset_seconds: outside line")
                if last is not None and offset < last:
                    errors.append(f"{cpath}: offsets must be non-decreasing")
                last = offset
                if cue.get("shape") not in MOUTH_SHAPES:
                    errors.append(f"{cpath}.shape: must be one of "
                                  f"{sorted(MOUTH_SHAPES)}")
                weight = cue.get("weight", 1.0)
                if type(weight) not in (int,float) or not math.isfinite(weight) or not 0 <= weight <= 1:
                    errors.append(f"{cpath}.weight: number in [0, 1] required")
    return errors


def placeholder_mouth_cues(duration_seconds, interval_seconds=0.18):
    """Honest placeholder mouth movement (labelled, never alignment).

    Alternates open/closed so a renderer can be wired and judged before
    real forced alignment exists. Callers must set
    ``mouth_cue_source: "placeholder"``.
    """
    if (type(duration_seconds) not in (int,float)
            or type(interval_seconds) not in (int,float)
            or not math.isfinite(duration_seconds) or not math.isfinite(interval_seconds)
            or duration_seconds<=0 or interval_seconds<=0):
        raise ValueError("duration and interval must be finite and positive")
    if duration_seconds/interval_seconds>100_000:
        raise ValueError("placeholder cue count exceeds bounded limit")
    cues, t, open_mouth = [], 0.0, True
    while t < duration_seconds:
        cues.append({"offset_seconds": round(t, 6),
                     "shape": "open" if open_mouth else "closed",
                     "weight": 0.8 if open_mouth else 0.0})
        t += interval_seconds
        open_mouth = not open_mouth
    cues.append({"offset_seconds": round(duration_seconds, 6),
                 "shape": "rest", "weight": 0.0})
    return cues


def cues_from_timing(timing_entries, line_meta):
    """Build cues from measured stem timing + per-line metadata.

    ``timing_entries``: [{name, start_seconds, end_seconds, sha256?}]
    as produced by packages/houma/dot/audio_timing.timing().
    ``line_meta``: {name: {character_id, text, expression?}}.
    Mouth cues are placeholders unless the caller replaces them with
    aligned cues and updates ``mouth_cue_source`` accordingly.
    """
    lines = []
    for entry in timing_entries:
        meta = line_meta.get(entry["name"], {})
        duration = entry["end_seconds"] - entry["start_seconds"]
        lines.append({
            "line_id": entry["name"],
            "character_id": meta.get("character_id", ""),
            "text": meta.get("text", ""),
            "expression": meta.get("expression"),
            "start_seconds": entry["start_seconds"],
            "end_seconds": entry["end_seconds"],
            "audio_sha256": entry.get("sha256"),
            "mouth_cue_source": "placeholder",
            "mouth_cues": placeholder_mouth_cues(duration),
        })
    doc = {"schema_version": CUES_SCHEMA, "lines": lines}
    errors = validate_cues(doc)
    if errors:
        raise ValueError("invalid timing cues:\n- " + "\n- ".join(errors))
    return doc
