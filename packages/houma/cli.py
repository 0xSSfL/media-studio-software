#!/usr/bin/env python3
"""Agent-invocable Houma CLI (argparse, JSON envelope, exit codes).

  cli.py validate-scene|validate-contract|validate-receipt <file.json>
  cli.py gate|package <master.mp4> --format H|V [--fps 24]
             [--expected-frames N] [--audio any|required|silent-slot]
  cli.py render|proof --out-dir DIR [--seconds 4] [--workers 4]
             Native H+V Dot proof (labelled substitute Phase-1 plate,
             silent slot, never publishable). HOUMA_ASSETS = cast tree.
             Shard receipts make reruns resume (skip verified shards).
  cli.py thumbnail --out-dir DIR [--plate cafe_wide.png | --substitute]
  cli.py insert --out-dir DIR --format H|V [--plate P | --substitute]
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


def _plate_arg(args, fmt, out_dir):
    """Explicit plate, labelled substitute, or the real art plate."""
    import config
    if getattr(args, "plate", None):
        p = Path(args.plate)
        if not p.is_file():
            raise FileNotFoundError(f"plate missing: {p}")
        return p, "explicit"
    if getattr(args, "substitute", False):
        import proof
        plate, name = proof.substitute_plate(fmt)
        out_dir.mkdir(parents=True, exist_ok=True)
        p = out_dir / f"substitute-plate-{fmt}.png"
        plate.save(p)
        return p, f"substitute-phase1:{name}"
    name = "cafe_wide.png" if fmt == "H" else "cafe_portrait.png"
    return config.plate_path(name), "phase2-plate"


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
    if args.cmd == "thumbnail":
        import cinema2_cover
        out = Path(args.out_dir)
        plate, kind = _plate_arg(args, "H", out)
        made = cinema2_cover.make(plate, out)
        return _emit(args.cmd, True, result={
            "thumbnail": str(made), "plate": str(plate), "plate_kind": kind,
            "publishable": False,
            "note": "illustrated cover; branding/title still proposed"})
    if args.cmd == "insert":
        import cinema2_insert
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        plate, kind = _plate_arg(args, args.format, out)
        cinema2_insert.run(plate, out, args.format)
        made = out / f"cinema2_cuff-insert-{args.format}.mp4"
        return _emit(args.cmd, made.is_file(), result={
            "insert": str(made), "frames": cinema2_insert.N,
            "plate_kind": kind, "publishable": False})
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
    if args.cmd == "light-tea":
        # Integrated Light Tea reproduction: dot/director2.py shards in
        # parallel + join_chunks verify. HOUMA_ASSETS = editable-project
        # root (art/ + houma-excellence/). Silent, never publishable.
        import os, time
        out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
        root = config.assets_root()
        if not root or not (root / "art").is_dir():
            raise FileNotFoundError("HOUMA_ASSETS must point at Light Tea editable-project root containing art/")
        # extract locked inserts if needed
        for fmt, src in (("H","cinema2_cuff-insert-H-locked.mkv"),("V","cinema2_cuff-insert-V.mp4")):
            d = root / "art" / f"insert-{fmt}"
            if not d.is_dir() or len(list(d.glob("*.png"))) < 72:
                d.mkdir(parents=True, exist_ok=True)
                sp.run(["ffmpeg","-v","error","-y","-i",str(root/"art"/src),str(d/"%03d.png")],check=True)
        env = dict(os.environ); env["HOUMA_ASSETS"]=str(root); env["HOUMA_SOURCE"]=str(root/"houma-excellence")
        jobs=[]; t0=time.time()
        for fmt,vert in (("H",[]),("V",["--vertical"])):
            for i,(s,e) in enumerate(((0,864),(864,1728))):
                chunk=out/f"light-tea-{fmt}{i}.mp4"
                jobs.append((fmt,chunk,sp.Popen([sys.executable,str(HERE/"dot"/"director2.py"),*vert,"--start",str(s),"--end",str(e),"--out",str(chunk)],env=env,stdout=sp.PIPE,stderr=sp.STDOUT,text=True)))
        for fmt,chunk,proc in jobs:
            o,_=proc.communicate()
            if proc.returncode: raise RuntimeError(f"director2 {chunk} failed: {o[-800:]}")
        import join_chunks
        results={}
        for fmt,profile,name in (("H","landscape","Light-Tea-1920x1080-integrated.mp4"),("V","portrait","Light-Tea-1080x1920-integrated.mp4")):
            results[fmt]=join_chunks.join([str(out/f"light-tea-{fmt}0.mp4"),str(out/f"light-tea-{fmt}1.mp4")],str(out/name),profile,24,1728)
        return _emit(args.cmd, all(r["ok"] for r in results.values()),
                     result={"formats":results,"elapsed_s":round(time.time()-t0,1),"publishable":False,"audio":"silent-slot"})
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
    p = sub.add_parser("thumbnail")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--plate")
    p.add_argument("--substitute", action="store_true")
    p = sub.add_parser("insert")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--format", choices=("H", "V"), default="H")
    p.add_argument("--plate")
    p.add_argument("--substitute", action="store_true")
    p = sub.add_parser("plates")
    p.add_argument("--textures-only", action="store_true")
    p.add_argument("--cameras", nargs="+",
                   default=["wide", "medium", "portrait", "up", "portrait_up"])
    p = sub.add_parser("light-tea")
    p.add_argument("--out-dir", required=True)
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
