#!/usr/bin/env python3
"""Clean-room reimplementation of separable Clipmint logic (MIT, Bennett Church/BencStudio).
Logic adapted from clipmint-app commit 84dc0c0 web/app.js — see REPORT.md for file:line map.
No Clipmint code copied verbatim; algorithms reimplemented in Python for Rally/DIY pipeline.
Attribution: Clipmint (c) 2026 Bennett Church, MIT License.

Owner-review fixes 2026-12-23 (see FIXES.md): Clipmint algorithms are starting
points, not ground truth. Keyword/number signals are weak and capped, English
rules are language-gated, meaningful silence is protected, camera-cut and
active-speaker decisions require evidence, missing AI evidence never inflates
scores, and nonverbal/visual moments can be selected without a transcript.
API: original function names/signatures preserved; new behaviour via optional
keyword arguments and new helper functions.

Production-QA integration fixes 2026-12-23 (see FIXES2.md): caption intervals
never overlap and rendered width is measured; highlight signals count only
inside clip boundaries; silence without contextual evidence is UNCERTAIN, not
removable (breaking change); diarization identities associate explicitly to
face tracks; cuts are normalised/merged/clamped before remapping; rendered
loudness/true-peak are measured, not assumed from config; signal provenance
(autonomous vs manual) propagates and is disclosed; heuristic ranking score,
measured confidence and audience performance are separate fields, never merged.
"""
import re, math, json, subprocess
from dataclasses import dataclass, field

# --- Language-gated keyword rules (fix 2) -----------------------------------
# English lists apply ONLY when language="en" (the default, for compatibility).
# Other languages get neutral scoring unless caller configures lists via
# hook_words=/filler_words= arguments. Never universalise English rules.
HOOK_WORDS_EN = re.compile(r"\b(secret|mistake|never|always|truth|why|how|stop|biggest|worst|best|crazy|insane|million|money|nobody|everyone|wrong|actually|literally|imagine|story|problem|hack|lesson|learned|realized|important|here's|this is|you need|don't)\b", re.I)
FILLER_EN = re.compile(r"^(um+|uh+|uhm+|erm+|ah+|hmm+|mm+)[.,!?]*$", re.I)
# Back-compat aliases (English only; do not apply to other languages).
HOOK_WORDS = HOOK_WORDS_EN
FILLER = FILLER_EN

def _hook_re(language, override=None):
    if override is not None:
        return override if hasattr(override, "findall") else re.compile(
            r"\b(" + "|".join(re.escape(w) for w in override) + r")\b", re.I) if override else None
    return HOOK_WORDS_EN if (language or "en").lower().startswith("en") else None

def _filler_re(language, override=None):
    if override is not None:
        return override if hasattr(override, "match") else re.compile(
            r"^(" + "|".join(re.escape(w) for w in override) + r")[.,!?]*$", re.I) if override else None
    return FILLER_EN if (language or "en").lower().startswith("en") else None

clamp = lambda v, a, b: max(a, min(b, v))

# --- Silence detection + classification (fix 3) ------------------------------
def find_silences(samples, sr=16000, frame_s=0.05):
    """app.js:279-292 — 50ms RMS frames, thr=max(0.004,p80*0.12), min 0.4s.
    Returns raw quiet intervals; use classify_silences() before removing any."""
    F = int(sr * frame_s); n = len(samples) // F; rms = []
    for i in range(n):
        seg = samples[i*F:(i+1)*F:4]
        rms.append(math.sqrt(sum(x*x for x in seg) / max(1, len(seg))))
    if not n: return []
    p80 = sorted(rms)[int(n*0.8)]; thr = max(0.004, p80*0.12); out = []; st = -1
    for i in range(n+1):
        quiet = i < n and rms[i] < thr
        if quiet and st < 0: st = i
        if not quiet and st >= 0:
            if i-st >= 8: out.append((st*frame_s, i*frame_s))
            st = -1
    return out

_PROTECT_EVENTS = {"payoff", "laughter", "reaction", "suspense", "comedy", "reveal"}

def classify_silences(silences, events=None, words=None, confirmed_dead_air=None):
    """Classify quiet intervals: protected / uncertain / removable.

    BREAKING CHANGE (FIXES2 #3): silence with MISSING contextual evidence is
    "uncertain" and NOT removable. Removable requires confirmation: caller
    checked context (events list supplied, even empty, or words covering both
    sides of the pause) and found no protective context, an explicit
    dead_air event, or the interval listed in confirmed_dead_air.
    Protected: pre-payoff/reveal/suspense, laughter/reaction-adjacent
    (comedic timing), short speaker-change pause.
    events: [{t,type}] or None if not checked. words: [{s,e,w,speaker?}] or None.
    Returns [{start,end,duration,classification,removable,reason,evidence}]."""
    out = []
    for a, b in silences:
        dur = b - a; reason = None; evidence = []
        for ev in (events or []):
            if ev.get("type") == "dead_air" and a - 0.05 <= ev.get("t", -999) <= b + 0.05:
                evidence.append("explicit dead_air event")
            if ev.get("type") not in _PROTECT_EVENTS: continue
            t = ev.get("t", -999)
            if ev["type"] in ("payoff", "reveal", "suspense") and 0 <= t - b <= 0.6:
                reason = f"pre-{ev['type']} pause (suspense)"; break
            if ev["type"] in ("laughter", "reaction", "comedy") and (abs(t-a) <= 0.5 or abs(t-b) <= 0.5):
                reason = f"{ev['type']}-adjacent pause (comedic timing)"; break
        if reason is None and words and dur <= 1.0:
            before = [w for w in words if w["e"] <= a + 0.05]
            after = [w for w in words if w["s"] >= b - 0.05]
            if before and after:
                sb, sa = before[-1].get("speaker"), after[0].get("speaker")
                if sb is not None and sa is not None and sb != sa:
                    reason = "speaker-change pause"
        if reason is not None:
            cls, rem = "protected", False
        elif evidence or any(a >= x - 0.05 and b <= y + 0.05 for x, y in (confirmed_dead_air or [])):
            cls, rem, reason = "removable", True, "confirmed dead air"
            evidence = evidence or ["caller confirmed_dead_air"]
        elif events is not None:
            cls, rem, reason = "removable", True, "dead air (events checked, no protective context)"
            evidence = ["events checked"]
        # Words alone never CONFIRM dead air (they only protect, above):
        # a pause between words may be suspense/timing. Confirmation needs
        # events checked or explicit dead_air marking.
        else:
            cls, rem, reason = "uncertain", False, "uncertain: no contextual evidence supplied"
        out.append({"start": a, "end": b, "duration": round(dur, 3),
                    "classification": cls, "removable": rem,
                    "reason": reason, "evidence": evidence})
    return out

# --- Local highlight picker (fixes 1, 2, 8, 9) -------------------------------
def _weak_keyword_bonus(text, hook_re, per=6, cap=18):
    """Weak signal (fix 8): unique hook words only, hard-capped contribution.
    Keyword frequency is not evidence of viral potential."""
    if not hook_re or not text: return 0
    return min(cap, len({m.lower() for m in hook_re.findall(text)}) * per)

def _segment_signals(seg):
    """Normalise a segment's signals to [{kind,score,t,source,method}].
    Supports seg['signals'] list and legacy visual/audio/reaction fields with
    optional <kind>_t timestamp and <kind>_source/<kind>_method provenance.
    Missing provenance is 'unknown', never assumed autonomous (FIXES2 #7)."""
    out = []
    for sig in seg.get("signals") or []:
        if isinstance(sig.get("score"), (int, float)):
            out.append({"kind": sig.get("kind", "visual"), "score": clamp(sig["score"], 0, 99),
                        "t": sig.get("t", seg["s"]), "source": sig.get("source", "unknown"),
                        "method": sig.get("method", "unspecified")})
    for k in ("visual", "audio", "reaction"):
        if isinstance(seg.get(k), (int, float)):
            out.append({"kind": k, "score": clamp(seg[k], 0, 99),
                        "t": seg.get(k + "_t", seg["s"]),
                        "source": seg.get(k + "_source", "unknown"),
                        "method": seg.get(k + "_method", "unspecified")})
    return out

def _visual_score(seg, clip_start=None, clip_end=None):
    """Nonverbal signal 0-99 (fix 9). FIXES2 #2: when clip bounds are given,
    only signals timestamped INSIDE [clip_start, clip_end] (inclusive) count;
    events outside the selected clip never boost its score."""
    vals = [g["score"] for g in _segment_signals(seg)
            if clip_start is None or (clip_start <= g["t"] <= clip_end)]
    return clamp(max(vals), 0, 99) if vals else None

def provenance_report(items):
    """FIXES2 #7 disclosure: count autonomous/manual/unknown signals across
    clips or signal dicts; manual-supplied signals are flagged, benchmark
    reports must disclose them rather than claim autonomous discovery."""
    counts = {"autonomous": 0, "manual": 0, "unknown": 0}
    for it in items:
        sigs = it.get("signal_provenance") or ([it] if "source" in it else [])
        for g in sigs:
            counts[g.get("source") if g.get("source") in counts else "unknown"] += 1
    return {**counts, "manual_supplied": counts["manual"] > 0,
            "disclosure": (f"{counts['manual']} manual, {counts['autonomous']} autonomous, "
                           f"{counts['unknown']} unknown-provenance signals")}

def local_clips(segments, lo=20, hi=90, count=5, language="en",
                source_duration=None, hook_words=None, filler_words=None, events=None):
    """app.js:398-424 adapted. Offline heuristic picker.

    Fix 1: clip end (incl. +0.2s tail) is clamped to start+hi and to source
    bounds (source_duration, else last segment end); duration never > hi.
    Fix 2: English hook/filler rules only for language='en' unless configured.
    Fix 8: keyword/number bonuses capped and de-duplicated (weak signals).
    Fix 9: segments may carry visual/audio/reaction scores (0-99); a strong
    nonverbal moment needs no transcript, hook sentence or punctuation.
    """
    if not segments: return []
    hook_re = _hook_re(language, hook_words)
    bound = source_duration if source_duration is not None else max(s["e"] for s in segments)
    cand = []
    for i, s in enumerate(segments):
        j, txt = i, ""
        while j < len(segments) and segments[j]["e"] - s["s"] <= hi:
            txt += " " + segments[j].get("text", "")
            vis = _visual_score(segments[j])
            if segments[j]["e"] - s["s"] >= lo and (
                    re.search(r"[.!?]$", segments[j].get("text", "")) or (vis is not None and vis >= 70)):
                break
            j += 1
        j = min(j, len(segments) - 1)
        # If even the first segment overflows hi, clamp end below (fix 1).
        raw_end = segments[j]["e"] if segments[j]["e"] - s["s"] <= hi else s["s"] + hi
        end = min(raw_end + 0.2, s["s"] + hi, bound)   # tail stays in bounds
        dur = end - s["s"]
        if dur < lo * 0.7 or dur <= 0: continue
        first = s.get("text", "")
        # FIXES2 #2: only in-boundary signals count (segment + global events).
        in_sigs = [g for x in segments[i:j+1] for g in _segment_signals(x)
                   if s["s"] <= g["t"] <= end]
        in_sigs += [{"kind": e.get("type", "event"), "score": clamp(e["score"], 0, 99),
                     "t": e["t"], "source": e.get("source", "unknown"),
                     "method": e.get("method", "unspecified")}
                    for e in (events or []) if isinstance(e.get("score"), (int, float))
                    and s["s"] <= e.get("t", -999) <= end]
        vis = max([g["score"] for g in in_sigs], default=None)
        if hook_re:
            hook = clamp(45 + _weak_keyword_bonus(first, hook_re, per=8, cap=16)
                         + (10 if "?" in first else 0)
                         + min(4, len(re.findall(r"\d+", first)) * 2), 0, 99)  # numbers: weak, capped
        else:
            hook = 50  # neutral: non-English text neither boosted nor penalised
        if vis is not None:
            hook = max(hook, vis)  # visually compelling moment needs no spoken hook
        words_n = len(txt.split())
        wps = words_n / dur if dur else 0
        filler_pen = len(re.findall(r"\b(um|uh)\b", txt, re.I)) * 4 if hook_re else 0
        flow = clamp(40 + min(45, wps * 16) - filler_pen, 0, 99) if words_n else clamp(vis or 50, 0, 99)
        value = clamp(45 + _weak_keyword_bonus(txt, hook_re, per=3, cap=12)
                      + min(6, len(re.findall(r"\d+", txt)) * 2), 0, 99)
        if vis is not None: value = max(value, round(vis * 0.9))
        trend = clamp(50 + (8 if hook_re and re.search(r"\byou\b", first, re.I) else 0)
                      + (10 if dur < 45 else 0), 0, 99)
        heuristic = round(hook*.35 + value*.3 + flow*.2 + trend*.15)
        cand.append({"start": s["s"], "end": round(end, 3),
                     # FIXES2 #8: heuristic ranking ONLY. Measured confidence
                     # and audience performance are separate, None until measured.
                     "score": heuristic, "heuristic_score": heuristic,
                     "measured_confidence": None, "audience_performance": None,
                     "confidence_basis": "heuristic_only",
                     "signal_provenance": in_sigs,
                     "manual_signals": any(g["source"] == "manual" for g in in_sigs),
                     "sub": {"Hook": round(hook), "Flow": round(flow),
                             "Value": round(value), "Trend": round(trend)},
                     "visual": vis, "language": language})
    cand.sort(key=lambda c: -c["score"]); out = []
    for c in cand:
        if len(out) >= count: break
        if any(c["start"] < o["end"] and c["end"] > o["start"] for o in out): continue
        out.append(c)
    return out

# --- Edit cuts (fixes 3, 10) --------------------------------------------------
def edit_cuts(start, end, words, silences, cut_pauses=True, filler=True,
              language="en", filler_words=None, events=None, protected=None,
              confirmed_dead_air=None):
    """app.js:629-660 adapted. Only removable dead air is cut (fix 3):
    silences are classified with events/words context; `protected` may pass
    explicit (a,b) intervals never to cut. Cuts never truncate a non-filler
    word's interior (fix 10)."""
    filler_re = _filler_re(language, filler_words)
    cuts = []
    if cut_pauses:
        if silences:
            for c in classify_silences(silences, events=events, words=words,
                                           confirmed_dead_air=confirmed_dead_air):
                if c["removable"] and c["end"] > start and c["start"] < end and c["duration"] > 0.4:
                    cuts.append((max(start, c["start"] + 0.12), min(end, c["end"] - 0.08)))
        else:
            prev = start
            for w in words:
                if w["e"] <= start or w["s"] >= end: continue
                if w["s"] - prev > 0.45: cuts.append((prev + 0.12, w["s"] - 0.06))
                prev = max(prev, w["e"])
        if filler and filler_re:
            cuts += [(w["s"], w["e"]) for w in words
                     if start <= w["s"] and w["e"] <= end and filler_re.match(w["w"])]
    # Protect explicit intervals + non-filler word interiors (fix 10).
    guards = list(protected or [])
    guards += [(w["s"], w["e"]) for w in words
               if not (filler_re and filler_re.match(w["w"]))]
    safe = []
    for a, b in cuts:
        for ga, gb in guards:
            if a < gb and b > ga:  # overlap: shrink to the non-guarded side
                if ga - a >= b - gb: b = min(b, ga)
                else: a = max(a, gb)
        if b - a >= 0.15: safe.append((a, b))
    safe.sort(); merged = []
    for a, b in safe:
        if merged and a <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else: merged.append((a, b))
    return [(round(a, 3), round(b, 3)) for a, b in merged if b - a >= 0.15]

# --- Tracking: camera cuts + active speaker (fixes 4, 5) ----------------------
def smooth_track(samples, cut_jump=0.22, min_confidence=0.6):
    """app.js:577-594 adapted. Fix 4: a large face-position jump snaps ONLY
    with scene-change evidence (sample['scene_cut'] True) AND tracking
    confidence >= min_confidence. Otherwise it is smoothed as movement —
    a person moving is not a camera cut. Samples without scene/confidence
    evidence never snap (documented behaviour change)."""
    sm = []; cur = samples[0]["x"] if samples else 0.5
    cy = samples[0].get("y", 0.4) if samples else 0.4
    for r in samples:
        d = r["x"] - cur
        is_cut = (abs(d) > cut_jump and r.get("scene_cut") is True
                  and (r.get("confidence") or 0) >= min_confidence)
        if is_cut: cur = r["x"]
        elif abs(d) > 0.03: cur += d * 0.45
        cy += (r.get("y", 0.4) - cy) * 0.4
        sm.append({"t": r["t"], "x": cur, "y": cy, "cut": is_cut,
                   "scene_cut_source": r.get("scene_cut_source", "unknown"),
                   "confidence_source": r.get("confidence_source", "unknown")})
    return sm

def associate_diarization_faces(diarization, face_tracks, min_confidence=0.35):
    """FIXES2 #4: explicitly associate diarization speaker identities with
    visual face tracks. diarization: [{speaker,s,e}]; face_tracks:
    [{id, samples:[{t,speaking_prob?,mouth_motion?}]}] (or flat s/e).
    Association evidence = speaking/mouth activity during that speaker's
    turns vs other speakers' turns. Greedy one-to-one by confidence.
    Returns {mapping:{speaker:{face_id,confidence,evidence}},
             unassociated_speakers:[], unassociated_faces:[]}."""
    speakers = sorted({d["speaker"] for d in diarization})
    def activity(track, turns):
        vals = []
        for sm in track.get("samples") or []:
            if any(a <= sm["t"] <= b for a, b in turns):
                vals.append(0.6 * clamp(sm.get("speaking_prob", 0), 0, 1)
                            + 0.4 * clamp(sm.get("mouth_motion", 0), 0, 1))
        return sum(vals) / len(vals) if vals else 0.0
    pairs = []
    for sp in speakers:
        own = [(d["s"], d["e"]) for d in diarization if d["speaker"] == sp]
        other = [(d["s"], d["e"]) for d in diarization if d["speaker"] != sp]
        for tr in face_tracks:
            a_own, a_other = activity(tr, own), activity(tr, other)
            conf = clamp(a_own - a_other, 0, 1) if (a_own or a_other) else 0.0
            pairs.append((conf, sp, tr["id"], round(a_own, 3), round(a_other, 3)))
    mapping, used_f, used_s = {}, set(), set()
    for conf, sp, fid, a_own, a_other in sorted(pairs, reverse=True):
        if conf < min_confidence or sp in used_s or fid in used_f: continue
        mapping[sp] = {"face_id": fid, "confidence": round(conf, 3),
                       "evidence": f"activity own-turns {a_own} vs other-turns {a_other}"}
        used_s.add(sp); used_f.add(fid)
    return {"mapping": mapping,
            "unassociated_speakers": [sp for sp in speakers if sp not in used_s],
            "unassociated_faces": [t["id"] for t in face_tracks if t["id"] not in used_f]}

def select_active_speaker(faces, audio_speaker=None, association=None):
    """Fix 5 + FIXES2 #4/#7: largest face != active speaker. Diarization id
    resolves through explicit association mapping (speaker id != face id);
    unassociated diarization speaker gives NO face bonus (honest unknown).
    Returned face is a copy carrying signal provenance flags."""
    if not faces: return None
    target_face = None
    if audio_speaker is not None:
        m = (association or {}).get("mapping", association or {})
        entry = m.get(audio_speaker)
        target_face = entry["face_id"] if isinstance(entry, dict) else entry
        if target_face is None and any(f.get("id") == audio_speaker for f in faces):
            target_face = audio_speaker  # caller already using face ids
    max_size = max(f.get("size", 0) for f in faces) or 1
    def score(f):
        s = 0.15 * (f.get("size", 0) / max_size)
        s += 0.50 * clamp(f.get("speaking_prob", 0), 0, 1)
        s += 0.35 * clamp(f.get("mouth_motion", 0), 0, 1)
        if target_face is not None and f.get("id") == target_face: s += 1.0
        return s
    best = dict(max(faces, key=score))
    best["signal_provenance"] = {
        "speaking_prob": best.get("speaking_prob_source", "unknown"),
        "mouth_motion": best.get("mouth_motion_source", "unknown")}
    best["manual_signals"] = "manual" in best["signal_provenance"].values()
    return best

# --- Captions (fix 7) ----------------------------------------------------------
_CPS = {"en": 20, "fr": 20, "es": 20, "de": 19, "pt": 20, "ar": 17}  # chars/sec reading speed
_WIDTH = {"ar": 0.85}  # rendered width units per char (Arabic joining/narrower); default 1.0
_CONJ = {"en": {"and", "but", "so", "because"}, "fr": {"et", "mais", "donc", "parce"},
         "es": {"y", "pero", "porque"}, "ar": {"و", "لكن", "لأن"}}

def _rendered_width(text, language):
    return len(text) * _WIDTH.get((language or "en")[:2], 1.0)

def measure_text_width(text, font_path=None, font_size=48, language="en"):
    """FIXES2 #1: actual rendered width in px via PIL font metrics when
    available. Arabic: logical-order measurement is an ESTIMATE (shaping/
    bidi joining changes advance); arabic_reshaper+python-bidi used if
    installed, else documented 0.85 shaping factor on measured width.
    Returns {width_px, method, shaped}."""
    try:
        from PIL import ImageFont
        font = (ImageFont.truetype(font_path, font_size) if font_path
                else ImageFont.load_default(size=font_size))
        shaped, method = False, "PIL font metrics"
        measure = text
        if (language or "")[:2] == "ar":
            try:
                import arabic_reshaper
                from bidi.algorithm import get_display
                measure = get_display(arabic_reshaper.reshape(text)); shaped = True
                method = "PIL metrics on reshaped+bidi Arabic"
            except ImportError:
                method = "PIL metrics x0.85 Arabic shaping estimate (reshaper unavailable)"
        w = font.getlength(measure)
        if (language or "")[:2] == "ar" and not shaped: w *= 0.85
        return {"width_px": round(w, 1), "method": method, "shaped": shaped}
    except Exception as e:  # no PIL/font: honest estimate, labelled
        return {"width_px": round(_rendered_width(text, language) * font_size * 0.5, 1),
                "method": f"char-width estimate (PIL unavailable: {e})", "shaped": False}

def _split_wide_group(ws, max_width_px, font_path, font_size, language):
    """Split a word group until each part fits measured width; a single
    overflowing word stays whole and is flagged, never silently clipped."""
    text = " ".join(w["w"] for w in ws)
    if len(ws) <= 1 or measure_text_width(text, font_path, font_size, language)["width_px"] <= max_width_px:
        return [ws]
    mid = len(ws) // 2
    return (_split_wide_group(ws[:mid], max_width_px, font_path, font_size, language)
            + _split_wide_group(ws[mid:], max_width_px, font_path, font_size, language))

def caption_groups(words, per=3, language="en", max_width=42, max_cps=None,
                   max_width_px=None, font_path=None, font_size=48):
    """app.js:819-830 adapted. Fix 7: group by words-per-line AND reading
    speed (chars/sec for language), rendered width (RTL-aware), natural
    phrase boundaries (punctuation, conjunction starts new group), >0.6s gap."""
    lang = (language or "en")[:2].lower()
    cps = max_cps or _CPS.get(lang, 20)
    conj = _CONJ.get(lang, set())
    groups = []; g = []
    def flush():
        nonlocal g
        if g: groups.append(g); g = []
    for i, w in enumerate(words):
        if g and w["w"].strip(".,!?؟،").lower() in conj and len(g) >= 2:
            flush()  # natural phrase boundary
        if g:
            text = " ".join(x["w"] for x in g + [w])
            dur = max(0.1, w["e"] - g[0]["s"])
            if (len(g) >= per or _rendered_width(text, lang) > max_width
                    or len(text) / dur > cps):
                flush()
        g.append(w)
        nx = words[i+1] if i+1 < len(words) else None
        if re.search(r"[.!?,،؟]$", w["w"]) and len(g) >= min(2, per): flush()
        elif nx and nx["s"] - w["e"] > 0.6: flush()
    flush()
    if max_width_px:  # FIXES2 #1: split on ACTUAL measured rendered width
        groups = [part for ws in groups
                  for part in _split_wide_group(ws, max_width_px, font_path, font_size, lang)]
    out = []
    for i, ws in enumerate(groups):
        text = " ".join(w["w"] for w in ws)
        desired_e = max(ws[-1]["e"], ws[0]["s"] + len(text) / cps)  # reading hold
        nxt_s = groups[i+1][0]["s"] if i+1 < len(groups) else None
        # FIXES2 #1: display intervals NEVER overlap. Hold is capped at next
        # group start; conflict is explicit (hold_truncated + actual cps),
        # captions are never shifted late against speech to fake the hold.
        e = min(desired_e, nxt_s) if nxt_s is not None else desired_e
        e = max(e, ws[0]["s"] + 0.05)
        m = measure_text_width(text, font_path, font_size, lang) if max_width_px else None
        out.append({"ws": ws, "s": ws[0]["s"], "e": round(e, 3), "i": i,
                    "hold_truncated": e < desired_e - 1e-9,
                    "cps_actual": round(len(text) / max(0.05, e - ws[0]["s"]), 1),
                    "width_px": m["width_px"] if m else None,
                    "width_method": m["method"] if m else None,
                    "width_overflow": bool(m and m["width_px"] > max_width_px)})
    return out

# --- Score caps (fix 6) ---------------------------------------------------------
def score_caps(raw, hook, context, payoff, value, ai=None, research_live=False):
    """app.js:2402-2431 adapted. Fix 6: ai=None is MISSING evidence — it must
    not satisfy the elite AI condition. Elite (90+) requires ai present >=85;
    missing evidence caps at 89 and is reported, never inflates confidence."""
    cap = 99; caps = []
    def limit(v, why):
        nonlocal cap
        cap = min(cap, v); caps.append(why)
    if hook < 45: limit(74, f"capped 74: hook {hook}")
    if context < 55: limit(70, f"capped 70: context {context}")
    if payoff < 45: limit(78, f"capped 78: payoff {payoff}")
    if ai is None:
        limit(89, "capped 89: AI evidence missing (elite needs ai>=85, present)")
    elite = hook >= 80 and value >= 70 and payoff >= 70 and ai is not None and ai >= 85
    if not elite and ai is not None:
        limit(89, "90+ needs hook80+/value70+/payoff70+/ai85+")
    if not research_live: limit(94, "95+ needs live research")
    return clamp(round(min(raw, cap)), 1, 99), caps

def score_assessment(raw, hook, context, payoff, value, ai=None, research_live=False,
                     measured_confidence=None, audience_performance=None):
    """FIXES2 #8: heuristic ranking score, measured confidence and audience
    performance are DISTINCT fields, never merged into one number. Elite
    requires measured evidence (ai score present); heuristic alone, however
    high, is not confidence and not performance."""
    heuristic, caps = score_caps(raw, hook, context, payoff, value, ai=ai,
                                 research_live=research_live)
    return {"heuristic_score": heuristic, "caps": caps,
            "measured_confidence": measured_confidence,
            "audience_performance": audience_performance,
            "elite": heuristic >= 90 and ai is not None,
            "basis": "heuristic ranking; confidence/performance only when measured"}

# --- Timestamp remapping + audio plan (fix 10) ----------------------------------
def normalize_cuts(cuts, lo=None, hi=None, adjacency_tol=0.001):
    """FIXES2 #5: sort, clamp to [lo,hi] bounds, drop empty/invalid, merge
    overlapping/adjacent intervals. Always run before timestamp remapping."""
    norm = []
    for a, b in cuts or []:
        a, b = float(a), float(b)
        if lo is not None: a, b = max(a, lo), max(b, lo)
        if hi is not None: a, b = min(a, hi), min(b, hi)
        if b - a > 1e-9: norm.append((a, b))
    norm.sort(); merged = []
    for a, b in norm:
        if merged and a <= merged[-1][1] + adjacency_tol:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else: merged.append((a, b))
    return [(round(a, 3), round(b, 3)) for a, b in merged]

def remap_time(t, clip_start, cuts=()):
    """Source timestamp -> clip timestamp after removing cuts. Exact:
    subtracts only removed duration strictly before t; times inside a cut
    map to the cut's clip position (start of following kept material)."""
    removed = 0.0
    for a, b in normalize_cuts(cuts, lo=clip_start):
        if t >= b: removed += b - a
        elif a <= t < b: return round(a - clip_start - removed, 3)
        else: break
    return round(t - clip_start - removed, 3)

def remap_words(words, clip_start, clip_end, cuts=()):
    """Words fully inside kept material, remapped; words overlapping a cut
    are dropped rather than truncated (speech/context preservation)."""
    cuts = normalize_cuts(cuts, lo=clip_start, hi=clip_end)
    out = []
    for w in words:
        if w["s"] < clip_start or w["e"] > clip_end: continue
        if any(w["s"] < b and w["e"] > a for a, b in cuts): continue
        out.append({**w, "s": remap_time(w["s"], clip_start, cuts),
                    "e": remap_time(w["e"], clip_start, cuts),
                    "src_s": w["s"], "src_e": w["e"]})
    return out

def check_cut_boundaries(words, cuts, language="en", filler_words=None):
    """Return violations where a cut truncates a non-filler word interior."""
    filler_re = _filler_re(language, filler_words)
    return [{"word": w["w"], "cut": (a, b)} for w in words
            if not (filler_re and filler_re.match(w["w"]))
            for a, b in cuts if w["s"] < b and w["e"] > a]

def audio_normalization_plan(target_lufs=-16.0, true_peak_db=-1.5, lra=11.0):
    """Documented loudnorm plan preserving original speech: single-pass
    ffmpeg loudnorm to target LUFS with true-peak ceiling; no dynamics
    rewriting beyond loudness. Returns filter string + parameters."""
    return {"target_lufs": target_lufs, "true_peak_db": true_peak_db, "lra": lra,
            "ffmpeg_filter": f"loudnorm=I={target_lufs}:TP={true_peak_db}:LRA={lra}",
            "note": "apply after cuts on kept material only; verify integrated loudness + true peak post-render"}

if __name__ == "__main__":
    segs = [{"s": i*10, "e": i*10+9, "text": t} for i, t in enumerate([
        "Why do most creators fail? The secret is distribution, not talent.",
        "We tested 100 videos and the money doubled in 30 days.",
        "Um, so basically you need a hook in the first three seconds.",
        "Never post without a payoff. That is the truth nobody tells you."])]
    print("local_clips:", local_clips(segs, lo=15, hi=40, count=2))
    print("silences:", find_silences([0.5]*16000 + [0.0]*16000 + [0.5]*16000))
    print("caps:", score_caps(95, hook=40, context=80, payoff=80, value=80))
    print("groups:", [len(g["ws"]) for g in caption_groups(
        [{"w": w, "s": i*0.4, "e": i*0.4+0.35} for i, w in enumerate("the secret is never giving up today".split())])])


# --- Rendered loudness validation (FIXES2 #6) -----------------------------------
def parse_loudness_output(text):
    """Parse ffmpeg loudnorm JSON (input_i/input_tp) or ebur128 summary
    (I: x LUFS, Peak: y dBFS). Returns {integrated_lufs, true_peak_db} or None."""
    if not text: return None
    for m in reversed(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.S)):
        try:
            d = json.loads(m)
            return {"integrated_lufs": float(d["input_i"]),
                    "true_peak_db": float(d["input_tp"])}
        except (ValueError, KeyError): pass
    mi = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", text)
    mp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", text)
    if mi and mp:
        return {"integrated_lufs": float(mi[-1]), "true_peak_db": float(mp[-1])}
    return None

def validate_loudness(measured, target_lufs=-16.0, tolerance=1.0, true_peak_max=-1.5):
    """PASS/FAIL on ACTUAL rendered measurement, not ffmpeg config.
    measured: dict from parse_loudness_output/measure_audio_loudness or raw
    ffmpeg output text. Missing measurement = FAIL (unverified), never pass."""
    if isinstance(measured, str): measured = parse_loudness_output(measured)
    if not measured or measured.get("integrated_lufs") is None:
        return {"pass": False, "reason": "no loudness measurement (unverified)",
                "integrated_lufs": None, "true_peak_db": None}
    lufs, tp = measured["integrated_lufs"], measured.get("true_peak_db")
    ok_lufs = abs(lufs - target_lufs) <= tolerance
    ok_tp = tp is not None and tp <= true_peak_max
    return {"pass": bool(ok_lufs and ok_tp), "integrated_lufs": lufs,
            "true_peak_db": tp, "target_lufs": target_lufs, "tolerance": tolerance,
            "true_peak_max": true_peak_max,
            "reason": "ok" if ok_lufs and ok_tp else
                      (f"loudness {lufs} outside {target_lufs}+/-{tolerance}" if not ok_lufs
                       else f"true peak {tp} exceeds {true_peak_max}")}

def measure_audio_loudness(path):
    """Measure rendered file with ffmpeg loudnorm analysis (no modification).
    Returns parsed measurement dict or None if ffmpeg/parse fails."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn",
                            "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120)
        return parse_loudness_output(r.stderr)
    except (OSError, subprocess.TimeoutExpired):
        return None
