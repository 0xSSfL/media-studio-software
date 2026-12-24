#!/usr/bin/env python3
"""Validate channel profiles against channel-profile/1 (stdlib only).

Usage: python3 validate.py PROFILE.json [PROFILE.json ...]
Prints one JSON object per file; exit 0 only if all valid.
This is a focused validator for the shipped schema subset, not a general
JSON Schema engine; external tools may use channel-profile.schema.json.
"""
import json, re, sys
from pathlib import Path

KINDS = {"original", "clipping", "explanation", "hybrid"}
STATUSES = {"sample", "proposed", "active", "paused", "retired"}
SOURCES = {"original", "licensed", "authorized-third-party",
           "public-domain", "campaign-supplied"}
TOP = {"schema_version", "channel_id", "kind", "status", "display_name",
       "platforms", "audience", "language", "content_pillars", "branding",
       "source_policy", "production", "publishing", "economics", "notes"}
REQUIRED = ["schema_version", "channel_id", "kind", "status", "audience",
            "language", "content_pillars", "source_policy", "production",
            "publishing", "economics"]


def _str(errors, obj, key, path, required=False):
    if key not in obj:
        if required:
            errors.append(f"{path}.{key}: required")
        return
    if not isinstance(obj[key], str) or not obj[key].strip():
        errors.append(f"{path}.{key}: non-empty string required")


def _obj(errors, profile, key, required_fields, allowed):
    v = profile.get(key)
    if not isinstance(v, dict):
        errors.append(f"{key}: object required")
        return {}
    for f in required_fields:
        if f not in v:
            errors.append(f"{key}.{f}: required")
    for f in v:
        if f not in allowed:
            errors.append(f"{key}.{f}: unknown field")
    return v


def _str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def validate(profile):
    errors = []
    if not isinstance(profile, dict):
        return ["profile: JSON object required"]
    for f in REQUIRED:
        if f not in profile:
            errors.append(f"{f}: required")
    for f in profile:
        if f not in TOP:
            errors.append(f"{f}: unknown field")
    if profile.get("schema_version") != "channel-profile/1":
        errors.append("schema_version: must be 'channel-profile/1'")
    cid = profile.get("channel_id", "")
    if not isinstance(cid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", cid):
        errors.append("channel_id: lowercase slug 2-64 chars required")
    if not isinstance(profile.get("kind"), str) or profile.get("kind") not in KINDS:
        errors.append(f"kind: one of {sorted(KINDS)}")
    if not isinstance(profile.get("status"), str) or profile.get("status") not in STATUSES:
        errors.append(f"status: one of {sorted(STATUSES)}")
    if profile.get("status") == "sample" and not str(
            profile.get("display_name", "")).upper().startswith("SAMPLE"):
        errors.append("display_name: sample profiles must start with SAMPLE")

    for opt in ("display_name", "notes"):
        if opt in profile:
            _str(errors, profile, opt, "profile")
    if "branding" in profile:
        br = _obj(errors, profile, "branding", [],
                  {"identity_notes", "packaging_notes", "thumbnail_style",
                   "title_style", "asset_refs"})
        for k in ("identity_notes", "packaging_notes", "thumbnail_style", "title_style"):
            if k in br:
                _str(errors, br, k, "branding")
        if "asset_refs" in br and not _str_list(br["asset_refs"]):
            errors.append("branding.asset_refs: list of strings required")
    aud = _obj(errors, profile, "audience", ["description", "editorial_promise"],
               {"description", "editorial_promise", "age_range"})
    _str(errors, aud, "description", "audience", True)
    _str(errors, aud, "editorial_promise", "audience", True)

    lang = _obj(errors, profile, "language", ["primary", "target_market"],
                {"primary", "secondary", "target_market", "caption_languages"})
    _str(errors, lang, "primary", "language", True)
    if isinstance(lang.get("primary"), str) and len(lang["primary"]) < 2:
        errors.append("language.primary: at least 2 characters")
    for k in ("secondary", "caption_languages"):
        if k in lang and not _str_list(lang[k]):
            errors.append(f"language.{k}: list of strings required")
    if "age_range" in aud and not isinstance(aud["age_range"], str):
        errors.append("audience.age_range: string required")
    _str(errors, lang, "target_market", "language", True)

    pillars = profile.get("content_pillars")
    if not isinstance(pillars, list) or not pillars or not all(
            isinstance(p, str) and p.strip() for p in pillars):
        errors.append("content_pillars: non-empty list of strings required")

    sp = _obj(errors, profile, "source_policy",
              ["allowed_sources", "authorization_required"],
              {"allowed_sources", "authorization_required",
               "authorization_notes", "prohibited"})
    allowed = sp.get("allowed_sources")
    if not _str_list(allowed) or not allowed or not set(allowed) <= SOURCES or len(set(allowed)) != len(allowed):
        errors.append(f"source_policy.allowed_sources: non-empty subset of {sorted(SOURCES)}")
    if not isinstance(sp.get("authorization_required"), bool):
        errors.append("source_policy.authorization_required: boolean required")
    # Clipping third-party material without authorization is never valid here.
    if _str_list(allowed) and set(allowed) & {"authorized-third-party", "licensed", "campaign-supplied"} \
            and sp.get("authorization_required") is not True:
        errors.append("source_policy: third-party/licensed/campaign sources require authorization_required=true")
    if profile.get("kind") == "clipping" and _str_list(allowed) \
            and allowed == ["original"]:
        errors.append("source_policy: clipping channel cannot claim original-only sources")

    prod = _obj(errors, profile, "production", ["workflow"],
                {"workflow", "format_notes", "typical_duration_s",
                 "qa_gates", "config_refs"})
    _str(errors, prod, "workflow", "production", True)
    for k in ("qa_gates", "config_refs"):
        if k in prod and not _str_list(prod[k]):
            errors.append(f"production.{k}: list of strings required")
    if "format_notes" in prod:
        _str(errors, prod, "format_notes", "production")
    dur = prod.get("typical_duration_s")
    if dur is not None:
        if not isinstance(dur, dict) or set(dur) - {"min", "max"} or any(
                not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0
                for v in dur.values()):
            errors.append("production.typical_duration_s: {min,max} non-negative numbers only")
            dur = None
    if isinstance(dur, dict) and isinstance(dur.get("min"), (int, float)) \
            and isinstance(dur.get("max"), (int, float)) and dur["min"] > dur["max"]:
        errors.append("production.typical_duration_s: min must be <= max")

    pub = _obj(errors, profile, "publishing", ["cadence", "feedback"],
               {"cadence", "approval_required", "feedback"})
    _str(errors, pub, "cadence", "publishing", True)
    fb = pub.get("feedback")
    if not isinstance(fb, dict):
        errors.append("publishing.feedback: object required")
    else:
        for f in fb:
            if f not in {"metrics", "review_cadence", "outcome_tracking"}:
                errors.append(f"publishing.feedback.{f}: unknown field")
        if not _str_list(fb.get("metrics")) or not fb.get("metrics"):
            errors.append("publishing.feedback.metrics: non-empty list required")
        _str(errors, fb, "review_cadence", "publishing.feedback", True)

    eco = _obj(errors, profile, "economics", ["cost_model"],
               {"cost_model", "budget_notes", "monetization",
                "unit_economics_notes"})
    _str(errors, eco, "cost_model", "economics", True)
    if "monetization" in eco and not _str_list(eco["monetization"]):
        errors.append("economics.monetization: list of strings required")
    if "approval_required" in pub and not isinstance(pub["approval_required"], bool):
        errors.append("publishing.approval_required: boolean required")
    if "prohibited" in sp and not _str_list(sp["prohibited"]):
        errors.append("source_policy.prohibited: list of strings required")

    platforms = profile.get("platforms", [])
    if not isinstance(platforms, list):
        errors.append("platforms: list required")
        platforms = []
    for p in platforms:
        if not isinstance(p, dict) or not isinstance(p.get("platform"), str) or not p["platform"].strip():
            errors.append("platforms[]: platform required")
            continue
        for f in p:
            if f not in {"platform", "handle", "url", "external_id"}:
                errors.append(f"platforms[].{f}: unknown field")
        if "url" in p and not (isinstance(p["url"], str) and re.fullmatch(r"https://[^/\s]+(/\S*)?", p["url"])):
            errors.append("platforms[].url: valid https URL required")
    return errors


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(json.dumps({"error": "usage: validate.py PROFILE.json [...]"}))
        return 2
    ok = True
    for name in argv:
        try:
            profile = json.loads(Path(name).read_text())
            errors = validate(profile)
        except Exception as e:  # unreadable/invalid JSON is a validation failure
            errors = [f"unreadable: {e}"]
        ok = ok and not errors
        print(json.dumps({"file": name, "valid": not errors, "errors": errors}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
