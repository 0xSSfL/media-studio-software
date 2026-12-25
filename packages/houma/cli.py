#!/usr/bin/env python3
"""Agent-invocable Houma CLI (argparse, JSON envelope, exit codes).

  cli.py validate-scene <scene-config.json>
  cli.py validate-contract <specialist-contract.json>
  cli.py validate-receipt <production-receipt.json>
  cli.py gate <master.mp4> --format H|V [--fps 24] [--expected-frames N]
             [--expected-duration S] [--audio any|required|silent-slot]
  cli.py package <master.mp4> --out-dir DIR [same gate intent]

Rendering itself is NOT exposed here: handoff renderer/assets are not
in this repo (media in D18 / handoff bundles). A missing asset is an
honest block, never substituted filler. See DOT-INTEGRATION.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packaging_gate  # noqa: E402
import scene_config  # noqa: E402

VALIDATORS = {
    "validate-scene": scene_config.validate_scene_config,
    "validate-contract": scene_config.validate_specialist_contract,
    "validate-receipt": scene_config.validate_receipt,
}


def _emit(command, ok, result=None, errors=None):
    print(json.dumps({"schema": "houma-cli/1", "command": command,
                      "ok": ok, "result": result, "errors": errors or []},
                     indent=2))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="houma", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in VALIDATORS:
        p = sub.add_parser(name)
        p.add_argument("file")
    for name in ("gate", "package"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--format", choices=("H", "V"))
        p.add_argument("--fps", type=float)
        p.add_argument("--expected-frames", type=int)
        p.add_argument("--expected-duration", type=float)
        p.add_argument("--audio", choices=("any", "required", "silent-slot"),
                       default="any")
        if name == "package":
            p.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)

    if args.cmd in VALIDATORS:
        try:
            data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return _emit(args.cmd, False, errors=[str(exc)])
        errors = VALIDATORS[args.cmd](data)
        return _emit(args.cmd, not errors,
                     result={"file": args.file}, errors=errors)

    intent = {"fmt": args.format, "fps": args.fps,
              "expected_frames": args.expected_frames,
              "expected_duration": args.expected_duration,
              "audio": args.audio}
    try:
        if args.cmd == "gate":
            result = packaging_gate.evaluate(args.file, **intent)
        else:
            result = packaging_gate.package(args.file, args.out_dir, **intent)
    except (ValueError, OSError) as exc:
        return _emit(args.cmd, False, errors=[str(exc)])
    return _emit(args.cmd, result["ok"], result=result,
                 errors=result["issues"])


if __name__ == "__main__":
    raise SystemExit(main())
