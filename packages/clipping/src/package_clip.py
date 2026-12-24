#!/usr/bin/env python3
"""Packaging step for clipping productions — quality gate enforced here.

This is the real workflow caller of quality_gate.py: it probes the actual
source and rendered output files (via the gate subprocess) and only then
copies the output into the destination package directory together with a
quality-gate.json evidence file. On gate FAIL it exits 1 and writes no
package, blocking delivery. Measured media facts are never caller-supplied;
only declared intent (--native-height/--crop-width/--role/
--expected-duration) is accepted.

Usage:
  package_clip.py --source SRC.mp4 --output OUT.mp4 --dest PACKAGE_DIR
      [--native-height N] [--crop-width N] [--role master|review]
      [--expected-duration SECONDS]
Exit 0 packaged, 1 gate FAIL (nothing written), 2 usage/destination error.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

GATE = Path(__file__).resolve().parent / "quality_gate.py"


def package(source, output, dest, native_height=None, crop_width=None,
            role="master", expected_duration=None):
    """Run the gate on the actual files; package only on PASS.

    Returns (exit_code, gate_result_or_None).
    """
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        print(f"error: destination {dest} exists and is not empty; refusing "
              "to overwrite or mix packages", file=sys.stderr)
        return 2, None
    cmd = [sys.executable, str(GATE), "--source", str(source),
           "--output", str(output), "--role", role, "--json"]
    if native_height is not None:
        cmd += ["--native-height", str(native_height)]
    if crop_width is not None:
        cmd += ["--crop-width", str(crop_width)]
    if expected_duration is not None:
        cmd += ["--expected-duration", str(expected_duration)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        print(f"error: quality gate produced no JSON (exit {proc.returncode}): "
              f"{proc.stderr.strip()[:300]}", file=sys.stderr)
        return 2, None
    if proc.returncode != 0 or not result.get("pass"):
        print("FAIL — packaging blocked, no package written")
        for issue in result.get("issues", []):
            print(f"- {issue}")
        return 1, result
    dest.mkdir(parents=True, exist_ok=True)
    packaged = dest / Path(output).name
    shutil.copy2(output, packaged)
    evidence = {"gate": result, "packaged_file": packaged.name}
    (dest / "quality-gate.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"PASS — packaged {packaged} with quality-gate.json evidence")
    return 0, result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="acquired source media file")
    parser.add_argument("--output", required=True, help="rendered output media file")
    parser.add_argument("--dest", required=True, help="destination package directory")
    parser.add_argument("--native-height", type=int, default=None,
                        help="declared intent: highest authorized native variant height")
    parser.add_argument("--crop-width", type=int, default=None,
                        help="declared intent: cropped source width before upscale")
    parser.add_argument("--role", choices=("master", "review"), default="master")
    parser.add_argument("--expected-duration", type=float, default=None,
                        help="declared intent: expected output duration in seconds")
    args = parser.parse_args(argv)
    code, _ = package(args.source, args.output, args.dest,
                      native_height=args.native_height, crop_width=args.crop_width,
                      role=args.role, expected_duration=args.expected_duration)
    return code


if __name__ == "__main__":
    sys.exit(main())
