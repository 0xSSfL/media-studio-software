#!/usr/bin/env python3
"""Native voice-production layer for Media Studio (stdlib only, offline).

Builds on voice.py provider adapters. Voice-first workflow:
script (original dialogue) -> provider-optimized text (pronunciation
dictionary, provider-specific) -> per-line stems + timing metadata ->
shot timing / mouth / expression cues -> captions + mix plan.
Selective regeneration: cache key per line; only changed lines re-plan.
No network, no credentials, no generation in this module.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass, field, asdict

@dataclass(frozen=True)
class DialogueLine:
    line_id: str; character_id: str; original_text: str
    provider: str = "elevenlabs"; emotion: str = ""; shot_id: str = ""
    pause_after_s: float = 0.4; kind: str = "dialogue"  # dialogue|narration
    def __post_init__(self):
        if not self.original_text.strip(): raise ValueError("original_text empty")
        if self.kind not in ("dialogue","narration"): raise ValueError("kind")
        if type(self.pause_after_s) not in (int,float) or not math.isfinite(self.pause_after_s) or self.pause_after_s<0: raise ValueError("pause_after_s")
        if not self.line_id or not self.character_id or not self.provider: raise ValueError("ids/provider required")

def apply_pronunciation(text, dictionary, provider):
    """dictionary: [{original, corrected, provider: 'universal'|name,
    status: 'validated'|'proposed'|'rejected'}]. Only validated entries
    for this provider (or universal) are applied; proposed/rejected and
    other-provider workarounds never leak across providers."""
    applied=[]
    for e in dictionary:
        if e.get("status")!="validated": continue
        if e.get("provider") not in ("universal",provider): continue
        if e["original"] in text:
            text=text.replace(e["original"],e["corrected"]); applied.append(e["original"])
    return text, applied

def cache_key(line, provider_text, voice_ref, model, settings, purpose="commercial"):
    payload=json.dumps({"line":line.line_id,"char":line.character_id,
        "provider":line.provider,"text":provider_text,"voice":voice_ref,"model":model,
        "emotion":line.emotion,"settings":settings,"purpose":purpose},ensure_ascii=False,sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()

def plan_lines(lines, catalogue_resolver, dictionary, cache=None, *, purpose="commercial"):
    """catalogue_resolver(character_id, provider)->entry dict.
    Returns per-line plan; cache maps cache_key->stem dict. Lines whose
    key is cached are 'reuse', others 'generate' (selective regen).
    Commercial use is the conservative default and requires current rights;
    explicit private-evaluation permits selected/locked evaluation voices,
    but does not imply public/commercial permission or authorize spending.
    """
    if purpose not in ("commercial", "private-evaluation"):
        raise ValueError("purpose must be commercial or private-evaluation")
    cache=cache or {}; plans=[]
    for line in lines:
        entry=catalogue_resolver(line.character_id,line.provider)
        ptext,applied=apply_pronunciation(line.original_text,dictionary,line.provider)
        key=cache_key(line,ptext,entry["voice_ref"],entry.get("model"),entry.get("settings",{}),purpose)
        model=entry.get("model") or ""
        evaluation_route = line.provider=="fish-audio" and (not model or model.endswith(":free"))
        rights=entry.get("rights") or {}
        selected = entry.get("status") in ("selected", "locked")
        commercial_allowed = (selected and rights.get("commercial_use") is True
                              and not evaluation_route)
        # Re-evaluate authorization for a cache hit too. Prior generation or
        # character selection cannot establish current commercial rights.
        allowed = commercial_allowed if purpose=="commercial" else (
            commercial_allowed or selected)
        if entry.get("status")=="retired":
            allowed=False
        action = ("reuse" if key in cache else "generate") if allowed else "blocked-rights"
        plans.append({"line_id":line.line_id,"character_id":line.character_id,
            "shot_id":line.shot_id,"kind":line.kind,"provider":line.provider,
            "model":entry.get("model"),"voice_label":entry.get("voice_label"),
            "voice_status":entry.get("status"),"rights":entry.get("rights"),
            "original_text":line.original_text,"provider_text":ptext,
            "pronunciation_applied":applied,"emotion":line.emotion,
            "pause_after_s":line.pause_after_s,"cache_key":key,
            "purpose":purpose,"commercial_allowed":commercial_allowed,
            "action":action,"stem":cache.get(key) if allowed else None})
    return plans

def voice_first_timeline(plans, stem_durations, start_s=0.0):
    """Shot timing driven by actual stem durations + pauses.
    stem_durations: line_id->seconds (measured, e.g. ffprobe).
    Returns cues with mouth/expression/gesture placeholders labelled."""
    if type(start_s) not in (int,float) or not math.isfinite(start_s) or start_s<0:
        raise ValueError("start_s must be a finite non-negative number")
    t=start_s; cues=[]
    for p in plans:
        if p.get("action")=="blocked-rights":
            raise ValueError(f"blocked voice rights for {p['line_id']}")
        dur=stem_durations.get(p["line_id"])
        if type(dur) not in (int,float) or not math.isfinite(dur) or dur<=0:
            raise ValueError(f"missing or invalid measured duration {p['line_id']}")
        pause=p["pause_after_s"]
        if type(pause) not in (int,float) or not math.isfinite(pause) or pause<0:
            raise ValueError(f"invalid pause {p['line_id']}")
        if not math.isfinite(t+dur+pause):
            raise ValueError("voice timeline exceeds finite range")
        cues.append({"line_id":p["line_id"],"character_id":p["character_id"],
            "shot_id":p["shot_id"],"start_s":round(t,3),"end_s":round(t+dur,3),
            "duration_s":dur,"expression":p["emotion"] or "neutral",
            "mouth_cue_source":"placeholder",
            "mouth_note":"derive visemes from provider timestamps/forced alignment; placeholder != lip-sync",
            "reaction_pause_after_s":p["pause_after_s"],
            "caption_text":p["original_text"]})
        t+=dur+p["pause_after_s"]
    return {"schema_version":"voice-first-timeline/1","total_s":round(cues[-1]["end_s"] if cues else start_s,3),"cues":cues}

def captions_srt(timeline):
    def ts(s):
        ms=int(round(s*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    out=[]
    for i,c in enumerate(timeline["cues"],1):
        out.append(f"{i}\n{ts(c['start_s'])} --> {ts(c['end_s'])}\n{c['caption_text']}\n")
    return "\n".join(out)

def mix_plan(timeline, stem_files, music=None, sfx=None, target_lufs=-16.0):
    """ffmpeg filter plan (data only): stems delayed to cue starts,
    loudnorm target, optional music ducked + sfx stems. Caller runs it."""
    inputs=[]; filters=[]
    for i,c in enumerate(timeline["cues"]):
        inputs.append(stem_files[c["line_id"]])
        filters.append(f"[{i}:a]adelay={int(c['start_s']*1000)}:all=1[d{i}]")
    labels="".join(f"[d{i}]" for i in range(len(timeline["cues"])))
    filters.append(f"{labels}amix=inputs={len(timeline['cues'])}:normalize=0,"
                   f"loudnorm=I={target_lufs}:TP=-1.5[voice]")
    return {"inputs":inputs,"filter_complex":";".join(filters),
            "music":music,"sfx":sfx or [],"target_lufs":target_lufs,
            "note":"music duck under voice; SFX stems placed at shot events"}

def usage_ledger(plans, estimates):
    """estimates: line_id->CostEstimate-like dict. Tracks usage/cost/
    licensing/settings per line; reuse lines cost 0 new."""
    rows=[]; credits=0.0; usd=0.0
    for p in plans:
        e=estimates.get(p["line_id"],{})
        new = p["action"]=="generate"
        c=(e.get("credits") or 0) if new else 0
        u=(e.get("amount_usd") or 0) if new else 0
        credits+=c; usd+=u
        rows.append({"line_id":p["line_id"],"provider":p["provider"],
            "model":p["model"],"action":p["action"],"credits":c,"usd":u,
            "commercial_use":p.get("commercial_allowed",False),
            "purpose":p.get("purpose","commercial")})
    return {"rows":rows,"total_new_credits":credits,"total_new_usd":round(usd,6)}
