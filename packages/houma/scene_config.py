#!/usr/bin/env python3
"""Houma scene-config / specialist-contract / receipt validation (stdlib).

First Dot-integration increment (2026-12-25). Provenance: the *contracts*
below are generalised from the owner-supplied Houma handoff of 2026-12-25
(Phase 1 "One at a Time", Phase 2 "Light Tea", knowledge transfer):
native H/V plates with per-format normalized anchors, an absolute frame
clock, solved prop contacts, silent replaceable voice slots, specialist
contracts and production receipts. No handoff episode code, story, cast
artwork or media is copied here; rendering code stays in the handoff /
D18 asset bundles until assets are restored and a proof is re-rendered.

This module is deterministic validation + coordinate math only. It never
renders, spends, publishes or grades artistic quality.
"""
from __future__ import annotations

import math

SCENE_SCHEMA = "houma-scene-config/1"
CONTRACT_SCHEMA = "houma-specialist-contract/1"
RECEIPT_SCHEMA = "houma-production-receipt/1"

# Native formats proven in the handoff; a format is a separately blocked
# plate+anchor set, never a crop of the other orientation.
NATIVE_FORMATS = {"H": (1920, 1080), "V": (1080, 1920)}
VOICE_STATUSES = {"silent-placeholder", "recorded-verified", "unverified"}
ROLES = {"story", "world", "character", "prop", "cinema", "audio", "qa",
         "engineering", "art", "editorial", "intelligence"}


def _is_num(v):
    if type(v) not in (int, float):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _obj(value, where, errors):
    if not isinstance(value, dict):
        errors.append(f"{where} must be an object")
        return {}
    return value


def _arr(value, where, errors):
    if not isinstance(value, list):
        errors.append(f"{where} must be an array")
        return []
    return value


def _flag(obj, key, where, errors):
    if key in obj and type(obj[key]) is not bool:
        errors.append(f"{where}.{key} must be a boolean")


def _raster(value, expected):
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(type(v) is int for v in value) and tuple(value) == expected)


def anchor_to_pixel(anchor, width, height):
    """Normalized top-left-origin anchor -> pixel (x, y). Anchors may sit
    slightly outside [0,1] (off-plate floor lines in the handoff do)."""
    return (anchor[0] * width, anchor[1] * height)


def expected_frames(duration_seconds, fps):
    return int(round(duration_seconds * fps))


def _check_anchor(value, where, errors):
    if not (isinstance(value, (list, tuple)) and len(value) == 2
            and all(_is_num(v) for v in value)):
        errors.append(f"{where}: anchor must be [x, y] numbers")
        return False
    if not (-0.5 <= value[0] <= 1.5 and -0.5 <= value[1] <= 1.5):
        errors.append(f"{where}: anchor {list(value)} far outside plate")
        return False
    return True


def validate_scene_config(cfg):
    """Return list of error strings; empty means valid."""
    errors = []
    if not isinstance(cfg, dict):
        return ["scene config must be a JSON object"]
    if cfg.get("schema") != SCENE_SCHEMA:
        errors.append(f"schema must be {SCENE_SCHEMA!r}")
    if not _text(cfg.get("episode")):
        errors.append("episode slug required")
    _flag(cfg, "publish_approved", "scene", errors)
    clock = _obj(cfg.get("clock"), "clock", errors)
    fps = clock.get("fps")
    if not (_is_num(fps) and 1 <= fps <= 120):
        errors.append("clock.fps must be a number in [1, 120]")
        fps = None
    start, end = clock.get("start_frame_inclusive"), \
        clock.get("end_frame_exclusive")
    valid_span = type(start) is int and type(end) is int and 0 <= start < end
    if not valid_span:
        errors.append("clock frames must satisfy 0 <= start < end (ints)")
    duration = cfg.get("duration_seconds")
    if duration is not None:
        if not (_is_num(duration) and duration > 0
                and (fps is None or _is_num(duration * fps))):
            errors.append("duration_seconds must be a positive finite number")
        elif fps is not None and valid_span:
            want = expected_frames(duration, fps)
            if end - start != want:
                errors.append(f"clock span {end-start} frames != duration*fps {want}")

    formats = cfg.get("formats")
    if not (isinstance(formats, dict) and formats):
        errors.append("formats must be a non-empty object keyed by H/V")
        formats = {}
    for name, spec in formats.items():
        where = f"formats.{name}"
        if name not in NATIVE_FORMATS:
            errors.append(f"{where}: unknown format (known H, V)")
            continue
        if not isinstance(spec, dict):
            errors.append(f"{where}: must be an object")
            continue
        dims = spec.get("dimensions")
        if not _raster(dims, NATIVE_FORMATS[name]):
            errors.append(
                f"{where}.dimensions must be native {list(NATIVE_FORMATS[name])}"
                " (native plate, not a crop)")
        if not _text(spec.get("plate")):
            errors.append(f"{where}.plate reference required")
        anchors = _obj(spec.get("anchors", {}), f"{where}.anchors", errors)
        # Explicit liquid roles only. overflow_path is the existing authored
        # handoff convention; other liquid paths can be named in liquid_paths.
        liquid_paths = {"overflow_path", "liquid_path"}
        for key in _arr(spec.get("liquid_paths", []), f"{where}.liquid_paths", errors):
            if not _text(key) or not key.endswith("_path") or key not in anchors:
                errors.append(f"{where}.liquid_paths must name existing path anchors")
            else:
                liquid_paths.add(key)
        if anchors:
            for key, val in anchors.items():
                if not _text(key):
                    errors.append(f"{where}.anchors keys must be nonempty strings")
                    continue
                if key.endswith("_path"):
                    if not (isinstance(val, list) and len(val) >= 2):
                        errors.append(f"{where}.anchors.{key}: path needs >=2 points")
                        continue
                    ys = []
                    for i, pt in enumerate(val):
                        if _check_anchor(pt, f"{where}.anchors.{key}[{i}]", errors):
                            ys.append(pt[1])
                    # Handoff flow-QA rule: liquid paths fall (screen y grows).
                    if key in liquid_paths and any(b < a - 1e-9 for a, b in zip(ys, ys[1:])):
                        errors.append(
                            f"{where}.anchors.{key}: path rises (y decreases);"
                            " liquid paths must not flow upward")
                elif key.endswith("_world"):
                    if not (isinstance(val, list) and len(val) == 3
                            and all(_is_num(v) for v in val)):
                        errors.append(f"{where}.anchors.{key}: world anchor must be [x,y,z]")
                elif _is_num(val):
                    pass  # e.g. recommend_actor_height
                else:
                    _check_anchor(val, f"{where}.anchors.{key}", errors)

    shots = cfg.get("shots")
    if not (isinstance(shots, list) and shots):
        errors.append("shots must be a non-empty list")
        shots = []
    seen = set()
    for i, shot in enumerate(shots):
        where = f"shots[{i}]"
        if not isinstance(shot, dict):
            errors.append(f"{where}: must be an object")
            continue
        sid = shot.get("id")
        if not _text(sid) or sid in seen:
            errors.append(f"{where}.id missing, invalid or duplicated: {sid!r}")
        else:
            seen.add(sid)
        sf, ef = shot.get("start_frame"), shot.get("end_frame_exclusive")
        if not (type(sf) is int and type(ef) is int and 0 <= sf < ef):
            errors.append(f"{where}: frames must satisfy 0 <= start < end_exclusive")
        elif valid_span and not (start <= sf and ef <= end):
            errors.append(f"{where}: frames outside episode clock")
        for fmt in _arr(shot.get("formats", []), f"{where}.formats", errors):
            if not _text(fmt) or fmt not in formats:
                errors.append(f"{where}: format {fmt!r} not declared in formats")
        for j, contact in enumerate(_arr(shot.get("contacts", []), f"{where}.contacts", errors)):
            cwhere = f"{where}.contacts[{j}]"
            if not isinstance(contact, dict) or not _text(contact.get("prop")) \
                    or not _text(contact.get("anchor")):
                errors.append(f"{cwhere}: prop and anchor required")
            # Contacts must be solved/achieved pins, not requested targets
            # (handoff: basin floated when requested grip was trusted).
            if isinstance(contact, dict) and contact.get("solved") is not True:
                errors.append(f"{cwhere}: solved must be true (achieved pin)")

    slots = _arr(cfg.get("voice_slots", []), "voice_slots", errors)
    for i, slot in enumerate(slots):
        where = f"voice_slots[{i}]"
        if not isinstance(slot, dict) or not _text(slot.get("id")):
            errors.append(f"{where}.id required")
            continue
        status = slot.get("status")
        if not _text(status) or status not in VOICE_STATUSES:
            errors.append(f"{where}.status must be one of {sorted(VOICE_STATUSES)}")
        _flag(slot, "publishable", where, errors)
        if status == "silent-placeholder" and slot.get("publishable") is True:
            errors.append(f"{where}: silent placeholder is never publishable")
    if cfg.get("publish_approved") is True and any(
            isinstance(s, dict) and s.get("status") != "recorded-verified"
            for s in slots):
        errors.append("publish_approved with non-verified voice slot")
    return errors


def validate_specialist_contract(c):
    errors = []
    if not isinstance(c, dict):
        return ["contract must be a JSON object"]
    if c.get("schema") != CONTRACT_SCHEMA:
        errors.append(f"schema must be {CONTRACT_SCHEMA!r}")
    for field in ("mission", "role"):
        if not _text(c.get(field)):
            errors.append(f"{field} required")
    if _text(c.get("role")) and c["role"] not in ROLES:
        errors.append(f"role must be one of {sorted(ROLES)}")
    for field in ("authorized_read_paths", "isolated_write_paths", "constraints"):
        values = _arr(c.get(field), field, errors)
        if not values or any(not _text(value) for value in values):
            errors.append(f"{field} must be a nonempty array of strings")
    bench = _obj(c.get("benchmark", {}), "benchmark", errors)
    if bench and not _text(bench.get("sha256")):
        errors.append("benchmark.sha256 required when benchmark named")
    outputs = _arr(c.get("outputs"), "outputs", errors)
    if not outputs:
        errors.append("outputs required")
    for i, out in enumerate(outputs):
        if not isinstance(out, dict) or not _text(out.get("path")) \
                or not _text(out.get("verification")):
            errors.append(f"outputs[{i}]: path and verification required")
    return errors


def validate_receipt(r):
    errors = []
    if not isinstance(r, dict):
        return ["receipt must be a JSON object"]
    if r.get("schema") != RECEIPT_SCHEMA:
        errors.append(f"schema must be {RECEIPT_SCHEMA!r}")
    if not _text(r.get("episode")):
        errors.append("episode required")
    _flag(r, "publish_approved", "receipt", errors)
    scope = _obj(r.get("owner_scope", {}), "owner_scope", errors)
    for key in ("publish", "external_spend", "upstream_write"):
        _flag(scope, key, "owner_scope", errors)
    if scope.get("publish") is True and r.get("publish_approved") is not True:
        errors.append("owner_scope.publish true but publish_approved not true")
    for i, m in enumerate(_arr(r.get("native_masters", []), "native_masters", errors)):
        where = f"native_masters[{i}]"
        if not isinstance(m, dict):
            errors.append(f"{where}: must be an object")
            continue
        fmt = m.get("format")
        if not _text(fmt) or fmt not in NATIVE_FORMATS:
            errors.append(f"{where}.format must be H or V")
        elif not _raster(m.get("raster"), NATIVE_FORMATS[fmt]):
            errors.append(f"{where}.raster must be native {list(NATIVE_FORMATS[fmt])}")
        exp, dec = m.get("expected_frames"), m.get("decoded_frames")
        if any(v is not None and (type(v) is not int or v <= 0) for v in (exp, dec)):
            errors.append(f"{where}: frame counts must be positive integers")
        elif exp is not None and dec is not None and exp != dec:
            errors.append(f"{where}: decoded {dec} != expected {exp} frames")
        if m.get("technical_status") == "pass" and not _text(m.get("sha256")):
            errors.append(f"{where}: pass requires sha256 evidence")
        if m.get("audio_status") == "silent" and r.get("publish_approved") is True:
            errors.append(f"{where}: silent master cannot be publish_approved")
    return errors


def check_shard_compatibility(shards):
    """Pure rule from handoff join_chunks: stream-copy concat demands
    identical codec config, fps and raster; audio state must match.
    shards: measured dicts {codec,width,height,fps,has_audio,frames}."""
    errors = []
    if not shards:
        return ["no shards"]
    first = shards[0]
    for i, s in enumerate(shards):
        for key in ("codec", "width", "height", "fps", "has_audio"):
            if s.get(key) != first.get(key):
                errors.append(
                    f"shard[{i}].{key}={s.get(key)!r} != shard[0] {first.get(key)!r}")
        if not (isinstance(s.get("frames"), int) and s["frames"] > 0):
            errors.append(f"shard[{i}].frames must be a positive int")
    return errors
