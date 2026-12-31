#!/usr/bin/env python3
"""Agent-invocable Houma CLI (argparse, JSON envelope, exit codes).

  cli.py validate-scene|validate-contract|validate-receipt <file.json>
  cli.py gate|package <master.mp4> --format H|V [--fps 24]
             [--expected-frames N] [--audio any|required|silent-slot]
  cli.py render|proof --out-dir DIR [--seconds 4] [--workers 4]
             Native H+V Dot proof (labelled substitute Phase-1 plate,
             silent slot, never publishable). HOUMA_ASSETS = cast tree.
             Shard receipts make reruns resume (skip verified shards).
  cli.py plates [--textures-only] [--cameras wide portrait ...]
             cafe_textures + Blender builders (BLENDER_BIN; honest
             error when Blender/plates are missing, no installs).
  cli.py audio-timing <stem> [stem...]   ffprobe timing, hash-keyed;
             silent stems are never publishable.
  cli.py join <chunk...> --format H|V --frames N --output master.mp4
  cli.py verify-native --landscape H.mp4 --portrait V.mp4 --frames N
             [--fps 24] [--board sheet.jpg]

Media is not in git: HOUMA_ASSETS points at the cast/art trees
(dot/config.py). A missing asset/tool is an honest error, never filler
(the proof's substitute plate is labelled in-frame and in its manifest).
"""
from __future__ import annotations

import argparse
import json
import subprocess as sp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "dot"))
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
                     indent=2, ensure_ascii=False))
    return 0 if ok else 1


def _dot_command(args):
    import config
    if args.cmd in ("render", "proof"):
        import proof
        result = proof.render_proof(args.out_dir, seconds=args.seconds,
                                    workers=args.workers,
                                    shard_seconds=args.shard_seconds)
        ok = all(f["audit_ok"] for f in result["formats"].values()) and result["native_framing_ok"]
        return _emit(args.cmd, ok, result=result,
                     errors=[] if ok else ["proof native audit or framing comparison failed"])
    if args.cmd == "plates":
        import cafe_textures
        maps = cafe_textures.make()
        result = {"cafe_maps": str(maps),
                  "maps": sorted(p.name for p in Path(maps).glob("*.jpg"))}
        if args.textures_only:
            return _emit(args.cmd, True, result=result)
        blender = config.blender_bin()  # honest FileNotFoundError if absent
        dot = HERE / "dot"
        cmds = [[blender, "-b", "-P", str(dot / "cafe_build.py"), "--",
                 *args.cameras]]
        for scene in ("street", "terrace"):
            for fmt in ("H", "V"):
                cmds.append([blender, "-b", "-P",
                             str(dot / "exterior_world.py"), "--",
                             "--scene", scene, "--format", fmt])
        result["blender"] = blender
        result["commands"] = [" ".join(c) for c in cmds]
        for cmd in cmds:
            proc = sp.run(cmd, text=True, capture_output=True)
            if proc.returncode:
                return _emit(args.cmd, False, result=result, errors=[
                    f"{' '.join(cmd)} failed: {proc.stderr[-800:]}"])
        result["art_dir"] = str(config.art_dir())
        return _emit(args.cmd, True, result=result)
    if args.cmd == "audio-timing":
        import audio_timing
        result = audio_timing.timing(args.stems, gap_seconds=args.gap)
        return _emit(args.cmd, True, result=result)
    if args.cmd == "join":
        import join_chunks
        result = join_chunks.join(
            args.chunks, args.output,
            "landscape" if args.format == "H" else "portrait",
            args.fps, args.frames)
        return _emit(args.cmd, result["ok"], result=result)
    if args.cmd == "verify-native":
        import verify_delivery
        from fractions import Fraction
        result = verify_delivery.verify_native_pair(
            args.landscape, args.portrait, args.frames,
            Fraction(str(args.fps)), args.board,
            black_policy="warn" if args.allow_authored_black else "fail")
        return _emit(args.cmd, result["ok"], result=result,
                     errors=[] if result["ok"] else ["native input audit or framing comparison failed"])
    raise AssertionError(args.cmd)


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
    for name in ("render", "proof"):
        p = sub.add_parser(name)
        p.add_argument("--out-dir", required=True)
        p.add_argument("--seconds", type=float, default=4)
        p.add_argument("--workers", type=int, default=4)
        p.add_argument("--shard-seconds", type=float, default=2)
    p = sub.add_parser("plates")
    p.add_argument("--textures-only", action="store_true")
    p.add_argument("--cameras", nargs="+",
                   default=["wide", "medium", "portrait", "up", "portrait_up"])
    p = sub.add_parser("audio-timing")
    p.add_argument("stems", nargs="+")
    p.add_argument("--gap", type=float, default=0.0)
    p = sub.add_parser("join")
    p.add_argument("chunks", nargs="+")
    p.add_argument("--format", choices=("H", "V"), required=True)
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--fps", default="24")
    p.add_argument("--output", required=True)
    p = sub.add_parser("verify-native")
    p.add_argument("--landscape", required=True)
    p.add_argument("--portrait", required=True)
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--fps", default="24")
    p.add_argument("--board")
    p.add_argument("--allow-authored-black", action="store_true")
    args = parser.parse_args(argv)

    if args.cmd in VALIDATORS:
        try:
            data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return _emit(args.cmd, False, errors=[str(exc)])
        errors = VALIDATORS[args.cmd](data)
        return _emit(args.cmd, not errors,
                     result={"file": args.file}, errors=errors)

    if args.cmd in ("gate", "package"):
        intent = {"fmt": args.format, "fps": args.fps,
                  "expected_frames": args.expected_frames,
                  "expected_duration": args.expected_duration,
                  "audio": args.audio}
        try:
            if args.cmd == "gate":
                result = packaging_gate.evaluate(args.file, **intent)
            else:
                result = packaging_gate.package(args.file, args.out_dir,
                                                **intent)
        except (ValueError, OSError) as exc:
            return _emit(args.cmd, False, errors=[str(exc)])
        return _emit(args.cmd, result["ok"], result=result,
                     errors=result["issues"])

    try:
        return _dot_command(args)
    except (ValueError, OSError, RuntimeError) as exc:
        return _emit(args.cmd, False, errors=[str(exc)])


if __name__ == "__main__":
    raise SystemExit(main())
