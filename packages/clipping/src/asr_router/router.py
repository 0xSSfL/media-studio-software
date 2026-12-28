#!/usr/bin/env python3
"""Dev-only ASR router. TinyASR (GPL-3.0-or-later code+weights) runs ONLY as an
isolated subprocess (harness binary); nothing here links/bundles it.
Policy: 10s windows -> TinyLID; silence or p<0.5 => abstain/unknown, no draft
captions invented. ar route -> TinyASR fast draft + fihrIA authority (if
--fihria). Other/unknown -> Turbo fallback command if given, else flagged.
fihrIA text, when present, is authority; TinyASR draft never overrides it."""
import argparse, json, os, struct, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
TRIAL = os.path.join(os.path.dirname(HERE), "tinyasr-trial")
SR = 16000

def run(cmd, timeout=600):
    t = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} rc={p.returncode}: {p.stderr[-400:]}")
    return p.stdout, round(time.time() - t, 3)

def to_f32(src, dst):
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR),
         "-f", "f32le", dst])

def lid_window(harness, models, f32path, label):
    out, wall = run([harness, "lid", os.path.join(models, "tinylid.bin"),
                     os.path.join(models, "silero_vad.onnx"), f32path, label])
    d = json.loads(out)
    whole = d["windows"][0]
    det = whole.get("detect_ar_fr_en_es", {})
    return {"speech_s": whole["speech_s"], "top5": whole.get("exact1_top5", {}),
            "detect": det, "wall_s": wall}

def tiny_draft(harness, models, f32path, lang="ar"):
    out, wall = run([harness, "asr", os.path.join(models, "ar.tzf"),
                     os.path.join(models, "silero_vad.onnx"), f32path, "1", lang])
    d = json.loads(out)
    words = [w for chunk in d["chunks"] for w in chunk]
    mono = all(words[i]["start"] <= words[i+1]["start"] for i in range(len(words)-1))
    return {"text": " ".join(w["text"] for w in words), "words": words,
            "timestamps_monotonic": mono, "decode_wall_s": d["decode_wall_s"],
            "wall_s": wall, "role": "draft_only_not_authority"}

def external(cmd_template, wavpath, timeout=1200):
    """Turbo/fihrIA fallback: command template with {wav}; must print JSON or text."""
    cmd = cmd_template.replace("{wav}", wavpath)
    out, wall = run(["bash", "-c", cmd], timeout=timeout)
    try:
        return {"result": json.loads(out), "wall_s": wall}
    except json.JSONDecodeError:
        return {"result": {"text": out.strip()}, "wall_s": wall}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--harness", default=os.path.join(TRIAL, "harness"))
    ap.add_argument("--models", default=os.path.join(TRIAL, "models"))
    ap.add_argument("--window", type=float, default=10.0)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--fihria-cmd", help="authority cmd template with {wav} (Darija)")
    ap.add_argument("--turbo-cmd", help="fallback/cross-check cmd template with {wav}")
    ap.add_argument("--out")
    a = ap.parse_args()
    result = {"input": a.audio, "window_s": a.window, "threshold": a.threshold,
              "policy": "tinylid router; fihria Darija authority; turbo fallback; "
                        "abstain silence/p<threshold; no invented captions",
              "segments": []}
    with tempfile.TemporaryDirectory() as td:
        f32 = os.path.join(td, "in.f32"); to_f32(a.audio, f32)
        raw = open(f32, "rb").read(); n = len(raw) // 4
        dur = n / SR; result["dur_s"] = round(dur, 2)
        w = int(a.window * SR)
        for i, s in enumerate(range(0, n, w)):
            e = min(n, s + w)
            if e - s < SR:  # <1s tail merged into abstain note
                result["segments"].append({"i": i, "start": round(s/SR,2),
                    "end": round(e/SR,2), "route": "abstain_short_tail"})
                continue
            seg_f32 = os.path.join(td, f"seg{i}.f32")
            open(seg_f32, "wb").write(raw[s*4:e*4])
            seg = {"i": i, "start": round(s/SR, 2), "end": round(e/SR, 2)}
            try:
                seg["lid"] = lid_window(a.harness, a.models, seg_f32, f"seg{i}")
            except Exception as ex:
                seg.update(route="error", error=str(ex),
                           fallback="turbo" if a.turbo_cmd else "none_flagged")
                result["segments"].append(seg); continue
            det = seg["lid"]["detect"]; p = det.get("p", 0)
            if seg["lid"]["speech_s"] == 0 or det.get("r") != 1:
                seg["route"] = "abstain_silence"; seg["captions"] = None
            elif p < a.threshold:
                seg["route"] = "unknown_low_confidence"; seg["captions"] = None
                seg["fallback"] = "turbo" if a.turbo_cmd else "none_flagged"
            else:
                seg["route"] = det["lang"]; seg["confidence"] = p
                if det["lang"] == "ar":
                    try:
                        seg["tiny_draft"] = tiny_draft(a.harness, a.models, seg_f32)
                        for wd in seg["tiny_draft"]["words"]:
                            wd["start"] = round(wd["start"] + s/SR, 2)
                            wd["end"] = round(wd["end"] + s/SR, 2)
                    except Exception as ex:
                        seg["tiny_draft_error"] = str(ex)
                    seg["authority"] = "fihria" if a.fihria_cmd else "pending_fihria"
                else:
                    seg["authority"] = "turbo" if a.turbo_cmd else "pending_turbo"
            # external authority/fallback on segment wav
            cmd = a.fihria_cmd if seg.get("authority") == "fihria" else (
                  a.turbo_cmd if seg.get("route") in ("unknown_low_confidence",) or
                  seg.get("authority") == "turbo" else None)
            if cmd:
                wav = os.path.join(td, f"seg{i}.wav")
                run(["ffmpeg","-y","-v","error","-f","f32le","-ar",str(SR),
                     "-ac","1","-i",seg_f32,wav])
                try:
                    seg["external"] = external(cmd, wav)
                except Exception as ex:
                    seg["external_error"] = str(ex)
                    seg["captions"] = None  # failure => flag, never invent
            result["segments"].append(seg)
    out = json.dumps(result, ensure_ascii=False, indent=1)
    if a.out: open(a.out, "w").write(out)
    print(out)

if __name__ == "__main__":
    main()
