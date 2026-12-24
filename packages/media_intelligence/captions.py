#!/usr/bin/env python3
"""Build ASS captions (libass handles RTL shaping) from caption JSON.

Input: [{start, end, text, style?}] in OUTPUT timeline seconds.
Stdlib only. Fonts/sizes/resolution/margins are parameters (CLI flags or a
JSON config file's "captions" section); defaults preserve the original
1280x720 Arabic caption design.

Usage:
  python3 captions.py IN.json OUT.ass [--font "Noto Sans Arabic"]
                      [--font-size 44] [--width 1280] [--height 720]
                      [--config config.json]
Stdout: one JSON summary object.
"""
import argparse
import json
import sys

DEFAULTS = {
    "width": 1280,
    "height": 720,
    "font": "Noto Sans Arabic",
    "font_size": 44,
    "hook_font": "Noto Kufi Arabic",
    "hook_font_size": 54,
    "margin_l": 90,
    "margin_r": 90,
    "margin_v": 42,
    "hook_margin_v": 36,
    "primary_colour": "&H00FFFFFF",
    "hook_colour": "&H0000D7FF",
    "outline_colour": "&H00000000",
    "back_colour": "&H99000000",
    "outline": 3,
    "shadow": 1,
}


def ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    sec = seconds % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def build_ass(rows, cfg=None) -> str:
    c = {**DEFAULTS, **(cfg or {})}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {c['width']}
PlayResY: {c['height']}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{c['font']},{c['font_size']},{c['primary_colour']},&H0000FFFF,{c['outline_colour']},{c['back_colour']},-1,0,0,0,100,100,0,0,1,{c['outline']},{c['shadow']},2,{c['margin_l']},{c['margin_r']},{c['margin_v']},1
Style: Hook,{c['hook_font']},{c['hook_font_size']},{c['hook_colour']},&H0000FFFF,{c['outline_colour']},{c['back_colour']},-1,0,0,0,100,100,0,0,1,{c['outline']},{c['shadow']},8,{c['margin_l']},{c['margin_r']},{c['hook_margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [head]
    for r in rows:
        style = r.get("style", "Cap")
        text = r["text"].replace("\n", "\\N")
        lines.append(f"Dialogue: 0,{ts(r['start'])},{ts(r['end'])},{style},,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Caption JSON -> ASS (RTL via libass).")
    ap.add_argument("input", help="caption JSON: [{start,end,text,style?}]")
    ap.add_argument("output", help="output .ass path")
    ap.add_argument("--config", help="JSON config file; uses its 'captions' section")
    ap.add_argument("--font")
    ap.add_argument("--font-size", type=int)
    ap.add_argument("--hook-font")
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    a = ap.parse_args(argv)
    cfg = {}
    if a.config:
        with open(a.config, encoding="utf-8") as fh:
            cfg = json.load(fh).get("captions", {})
    for k in ("font", "font_size", "hook_font", "width", "height"):
        v = getattr(a, k)
        if v is not None:
            cfg[k] = v
    with open(a.input, encoding="utf-8") as fh:
        rows = json.load(fh)
    with open(a.output, "w", encoding="utf-8") as fh:
        fh.write(build_ass(rows, cfg))
    print(json.dumps({"captions": len(rows), "out": a.output}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
