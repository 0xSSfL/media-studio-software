#!/usr/bin/env python3
"""Studio portability Phase 1: report-only doctor/plan, per-profile venvs,
safe recovery. Stdlib only. No provider calls, no upgrades, no system installs.
Default is read-only; mutation requires explicit --apply."""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILES = {
 "core": {"req": [], "desc": "stdlib core + skills validator"},
 "clipping": {"req": ["packages/clipping/requirements.lock.txt"], "desc": "clipping gates/ASR stack"},
 "transcription": {"req": ["packages/clipping/requirements.lock.txt"], "desc": "transcription/translation (fihrIA/Whisper models blocked pending approved hashes/licences)"},
 "voice": {"req": [], "desc": "voice planning/CueClock; Vox adapter optional, Linux original-fiction guard"},
 "animation": {"req": ["packages/houma/requirements.txt", "packages/creative_studio/requirements.txt"], "desc": "animation/rendering"},
 "intelligence": {"req": ["packages/media_intelligence/requirements.lock.txt"], "desc": "media intelligence/GIE inputs"},
}
PROFILES["full"] = {"req": sorted({r for p in PROFILES.values() for r in p["req"]}),
                    "desc": "union of profiles, isolated venvs, never merged deps"}
MODELS = {  # official existing pins only; others blocked, never guessed
 "vox-runtime": {"sha256": "8e649c1540f877d9d537ba87101c5db7939c8957b40968e946e3b080f3b0037b", "size": 24906326, "licence": "MIT", "status": "pinned-manual-acquisition"},
 "vox-q8": {"sha256": "b09cd3afab454f23922632fd474aa0d5d667e128e8bf36e81e77ec7e71fac64b", "size": 1565764064, "licence": "Apache-2.0", "status": "pinned-manual-acquisition"},
 "vox-mmproj": {"sha256": "2d0be367461d11e12a8544487491936a8f1d61d70d5313bb25dd50a4693be2ee", "size": 2007741504, "licence": "Apache-2.0", "status": "pinned-manual-acquisition"},
 "fihria": {"status": "BLOCKED: exact approved revision hash/licence required before auto-acquisition"},
 "whisper": {"status": "BLOCKED: exact approved revision hash/licence required before auto-acquisition"},
}
def home():
    if os.name == "nt": return Path(os.environ.get("APPDATA", Path.home())) / "media-studio"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "media-studio"
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def doctor():
    cfg = home() / "config.json"
    gpu = shutil.which("nvidia-smi") is not None
    return {"os": platform.system(), "python": platform.python_version(),
      "ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe")),
      "gpu_detected": gpu, "compute": "gpu-candidate-unverified" if gpu else "cpu",
      "windows": "supported-by-design-unverified" if os.name != "nt" else "current",
      "config": "configured/not verified" if cfg.exists() else "not configured",
      "profiles": {k: {"desc": v["desc"], "req": v["req"],
        "req_present": all((ROOT / r).exists() for r in v["req"])} for k, v in PROFILES.items()},
      "models": MODELS}
def plan(profile):
    if profile not in PROFILES: raise SystemExit(f"unknown profile {profile}")
    reqs = PROFILES[profile]["req"]
    return {"profile": profile, "venv": str(home() / "venvs" / profile),
      "requirements": reqs, "blocked": [r for r in reqs if not (ROOT / r).exists()],
      "actions": ["create staged venv", "pip install exact pins (no upgrades)",
                  "hash receipt", "atomic activation", "keep previous for rollback"],
      "note": "report-only; re-run with --apply to execute"}
def apply_profile(profile):
    p = plan(profile)
    if p["blocked"]: raise SystemExit(f"blocked, missing pins: {p['blocked']}")
    base = home() / "venvs"; base.mkdir(parents=True, exist_ok=True)
    staged = Path(tempfile.mkdtemp(prefix=profile + "-staged-", dir=base))
    try:
        subprocess.run([sys.executable, "-m", "venv", str(staged / "venv")], check=True)
        pip = staged / "venv" / ("Scripts" if os.name == "nt" else "bin") / "pip"
        for r in p["requirements"]:
            subprocess.run([str(pip), "install", "--no-upgrade", "-r", str(ROOT / r)], check=True)
        receipt = {"profile": profile, "requirements": {r: sha256(ROOT / r) for r in p["requirements"]},
                   "python": platform.python_version()}
        (staged / "receipt.json").write_text(json.dumps(receipt, indent=2))
        active, prev = base / profile, base / (profile + ".prev")
        if prev.exists(): shutil.rmtree(prev)
        if active.exists(): active.rename(prev)
        staged.rename(active)
        return {"installed": profile, "venv": str(active), "receipt": receipt,
                "rollback": str(prev) if prev.exists() else None}
    except BaseException:
        shutil.rmtree(staged, ignore_errors=True); raise
def rollback(profile):
    base = home() / "venvs"; active, prev = base / profile, base / (profile + ".prev")
    if not prev.exists(): raise SystemExit("no previous profile to roll back to")
    tmp = base / (profile + ".failed")
    if tmp.exists(): shutil.rmtree(tmp)
    if active.exists(): active.rename(tmp)
    prev.rename(active)
    return {"rolled_back": profile, "kept_failed": str(tmp)}
def safe_rel(rel):
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts: raise ValueError(f"unsafe path {rel}")
    return p
def verify_manifest(manifest_path, root):
    man = json.loads(Path(manifest_path).read_text()); root = Path(root); out = []
    for e in man["files"]:
        rel = safe_rel(e["path"]); f = root / rel
        if f.is_symlink(): raise ValueError(f"symlink rejected {rel}")
        ok = f.is_file() and f.stat().st_size == e["size"] and sha256(f) == e["sha256"]
        out.append({"path": str(rel), "ok": ok})
        if not ok: raise ValueError(f"verify failed {rel}")
    return out
def restore(manifest_path, src, dest):
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()): raise SystemExit("dest not empty; overwrite rejected")
    verify_manifest(manifest_path, src)
    staging = dest.with_name(dest.name + ".staging")
    if staging.exists(): shutil.rmtree(staging)
    staging.mkdir(parents=True)
    man = json.loads(Path(manifest_path).read_text())
    for e in man["files"]:
        rel = safe_rel(e["path"]); (staging / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(src) / rel, staging / rel)
    verify_manifest(manifest_path, staging)
    if dest.exists(): dest.rmdir()
    staging.rename(dest)
    return {"restored": str(dest), "files": len(man["files"]), "original_kept": str(src)}
def main(argv=None):
    a = argparse.ArgumentParser(prog="studio"); s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("doctor"); s.add_parser("profiles")
    for n in ("plan", "install", "rollback"):
        p = s.add_parser(n); p.add_argument("profile")
        if n == "install": p.add_argument("--apply", action="store_true")
    for n in ("verify", "restore"):
        p = s.add_parser(n); p.add_argument("manifest"); p.add_argument("src")
        if n == "restore": p.add_argument("dest")
    x = a.parse_args(argv)
    if x.cmd == "doctor": r = doctor()
    elif x.cmd == "profiles": r = {k: v["desc"] for k, v in PROFILES.items()}
    elif x.cmd == "plan": r = plan(x.profile)
    elif x.cmd == "install": r = apply_profile(x.profile) if x.apply else plan(x.profile)
    elif x.cmd == "rollback": r = rollback(x.profile)
    elif x.cmd == "verify": r = verify_manifest(x.manifest, x.src)
    else: r = restore(x.manifest, x.src, x.dest)
    print(json.dumps(r, indent=2)); return 0
if __name__ == "__main__": raise SystemExit(main())
