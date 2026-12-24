"""Source/output quality gate for clipping productions.

Permanent lesson (JarlSpunk V2 quality correction, owner-approved corrected
excerpt 2026-12-24): acquire highest practical authorized native quality,
preserve native fps, verify effective motion cadence, avoid unnecessary
crop/upscale/re-encode, quality-based master (CRF18) and review (>=720p,
CRF20-22) exports. Nominal fps != smooth motion; upscaling/duplicated frames
restore no detail. This gate fails exports that destroy gaming quality.

Usage: quality_gate.py '<source json>' '<output json>'
source: {"height":1080,"fps":30,"crop_width":1334}
output: {"width":1920,"height":1080,"fps":30,"bitrate":3311425}
Exit 0 PASS, 1 FAIL with issues printed.
"""
import json
import sys


def check(source, output, review=False):
    issues = []
    if source["height"] >= 720 and output["height"] < 720:
        issues.append("output below 720p despite >=720p source")
    if output["fps"] < source["fps"] - 0.5:
        issues.append("fps reduced below native source")
    bppf = output["bitrate"] / (output["width"] * output["height"] * output["fps"])
    if bppf < 0.04:
        issues.append(f"bitrate too low: {bppf:.3f} bits/pixel/frame")
    if output["width"] > source["crop_width"] * 1.5:
        issues.append("excessive upscale of cropped source")
    return issues


if __name__ == "__main__":
    issues = check(json.loads(sys.argv[1]), json.loads(sys.argv[2]))
    print("\n".join(issues) if issues else "PASS")
    sys.exit(1 if issues else 0)
