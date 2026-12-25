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
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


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
    if not cfg.get("episode"):
        errors.append("episode slug required")
    clock = cfg.get("clock") or {}
    fps = clock.get("fps")
    if not (_is_num(fps) and 1 <= fps <= 120):
        errors.append("clock.fps must be a number in [1, 120]")
        fps = None
    start, end = clock.get("start_frame_inclusive"), \
        clock.get("end_frame_exclusive")
    if not (isinstance(start, int) and isinstance(end, int)
            and 0 <= start < end):
        errors.append("clock frames must satisfy 0 <= start < end (ints)")
    elif fps and cfg.get("duration_seconds") is not None:
        want = expected_frames(cfg["duration_seconds"], fps)
        if end - start != want:
            errors.append(
                f"clock span {end-start} frames != duration*fps {want}")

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
        if list(dims or []) != list(NATIVE_FORMATS[name]):
            errors.append(
                f"{where}.dimensions must be native {list(NATIVE_FORMATS[name])}"
                " (native plate, not a crop)")
        if not spec.get("plate"):
            errors.append(f"{where}.plate reference required")
        anchors = spec.get("anchors") or {}
        if not isinstance(anchors, dict):
            errors.append(f"{where}.anchors must be an object")
        else:
            for key, val in anchors.items():
                if key.endswith("_path"):
                    if not (isinstance(val, list) and len(val) >= 2):
                        errors.append(f"{where}.anchors.{key}: path needs >=2 points")
                        continue
                    ys = []
                    for i, pt in enumerate(val):
                        if _check_anchor(pt, f"{where}.anchors.{key}[{i}]", errors):
                            ys.append(pt[1])
                    # Handoff flow-QA rule: liquid paths fall (screen y grows).
                    if any(b < a - 1e-9 for a, b in zip(ys, ys[1:])):
                        errors.append(
                            f"{where}.anchors.{key}: path rises (y decreases);"
                            " liquid/contact paths must not flow upward")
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
        if not sid or sid in seen:
            errors.append(f"{where}.id missing or duplicated: {sid!r}")
        seen.add(sid)
        sf, ef = shot.get("start_frame"), shot.get("end_frame_exclusive")
        if not (isinstance(sf, int) and isinstance(ef, int) and sf < ef):
            errors.append(f"{where}: frames must satisfy start < end_exclusive")
        elif isinstance(start, int) and isinstance(end, int) \
                and not (start <= sf and ef <= end):
            errors.append(f"{where}: frames outside episode clock")
        for fmt in shot.get("formats") or []:
            if fmt not in formats:
                errors.append(f"{where}: format {fmt!r} not declared in formats")
        for j, contact in enumerate(shot.get("contacts") or []):
            cwhere = f"{where}.contacts[{j}]"
            if not isinstance(contact, dict) or not contact.get("prop") \
                    or not contact.get("anchor"):
                errors.append(f"{cwhere}: prop and anchor required")
            # Contacts must be solved/achieved pins, not requested targets
            # (handoff: basin floated when requested grip was trusted).
            if isinstance(contact, dict) and contact.get("solved") is not True:
                errors.append(f"{cwhere}: solved must be true (achieved pin)")

    for i, slot in enumerate(cfg.get("voice_slots") or []):
        where = f"voice_slots[{i}]"
        if not isinstance(slot, dict) or not slot.get("id"):
            errors.append(f"{where}.id required")
            continue
        if slot.get("status") not in VOICE_STATUSES:
            errors.append(f"{where}.status must be one of {sorted(VOICE_STATUSES)}")
        if slot.get("status") == "silent-placeholder" \
                and slot.get("publishable") is True:
            errors.append(f"{where}: silent placeholder is never publishable")
    if cfg.get("publish_approved") is True and any(
            isinstance(s, dict) and s.get("status") != "recorded-verified"
            for s in cfg.get("voice_slots") or []):
        errors.append("publish_approved with non-verified voice slot")
    return errors


def validate_specialist_contract(c):
    errors = []
    if not isinstance(c, dict):
        return ["contract must be a JSON object"]
    if c.get("schema") != CONTRACT_SCHEMA:
        errors.append(f"schema must be {CONTRACT_SCHEMA!r}")
    for field in ("mission", "role", "authorized_read_paths",
                  "isolated_write_paths", "outputs", "constraints"):
        if not c.get(field):
            errors.append(f"{field} required")
    if c.get("role") and c["role"] not in ROLES:
        errors.append(f"role must be one of {sorted(ROLES)}")
    bench = c.get("benchmark") or {}
    if bench and not bench.get("sha256"):
        errors.append("benchmark.sha256 required when benchmark named")
    for i, out in enumerate(c.get("outputs") or []):
        if not isinstance(out, dict) or not out.get("path") \
                or not out.get("verification"):
            errors.append(f"outputs[{i}]: path and verification required")
    return errors


def validate_receipt(r):
    errors = []
    if not isinstance(r, dict):
        return ["receipt must be a JSON object"]
    if r.get("schema") != RECEIPT_SCHEMA:
        errors.append(f"schema must be {RECEIPT_SCHEMA!r}")
    if not r.get("episode"):
        errors.append("episode required")
    scope = r.get("owner_scope") or {}
    for key in ("publish", "external_spend", "upstream_write"):
        if scope.get(key) is True and r.get("publish_approved") is not True \
                and key == "publish":
            errors.append("owner_scope.publish true but publish_approved not true")
    for i, m in enumerate(r.get("native_masters") or []):
        where = f"native_masters[{i}]"
        if not isinstance(m, dict):
            errors.append(f"{where}: must be an object")
            continue
        fmt = m.get("format")
        if fmt not in NATIVE_FORMATS:
            errors.append(f"{where}.format must be H or V")
        elif list(m.get("raster") or []) != list(NATIVE_FORMATS[fmt]):
            errors.append(f"{where}.raster must be native {list(NATIVE_FORMATS[fmt])}")
        exp, dec = m.get("expected_frames"), m.get("decoded_frames")
        if exp is not None and dec is not None and exp != dec:
            errors.append(f"{where}: decoded {dec} != expected {exp} frames")
        if m.get("technical_status") == "pass" and not m.get("sha256"):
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
