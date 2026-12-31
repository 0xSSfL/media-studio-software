#!/usr/bin/env python3
"""Studio portability Phase 1 (revised): report-only doctor/plan default,
per-profile immutable generation venvs (never relocated), atomic active
pointer, strict recovery. Stdlib only, no provider calls/upgrades/system installs."""
import argparse, hashlib, json, os, platform, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PROFILES = {
 "core": {"req": [], "desc": "stdlib core + skills validator"},
 "clipping": {"req": ["packages/clipping/requirements.lock.txt"], "desc": "clipping gates/ASR stack"},
 "transcription": {"req": ["packages/clipping/requirements.lock.txt"], "desc": "transcription/translation; models blocked"},
 "voice": {"req": [], "desc": "voice planning/CueClock; Vox optional Linux guard"},
 "animation": {"req": ["packages/houma/requirements.txt", "packages/creative_studio/requirements.txt"], "desc": "animation/rendering"},
 "intelligence": {"req": ["packages/media_intelligence/requirements.lock.txt"], "desc": "media intelligence"},
}
MODELS = {
 "vox-runtime": {"url": "https://github.com/ggml-org/llama.cpp/releases/tag/b13843", "sha256": "8e649c1540f877d9d537ba87101c5db7939c8957b40968e946e3b080f3b0037b", "size": 24906326, "licence": "MIT", "status": "manual-acquisition-only"},
 "vox-q8": {"url": "https://huggingface.co/ggml-org/VoxCPM2-GGUF", "sha256": "b09cd3afab454f23922632fd474aa0d5d667e128e8bf36e81e77ec7e71fac64b", "size": 1565764064, "licence": "Apache-2.0", "status": "manual-acquisition-only"},
 "vox-mmproj": {"url": "https://huggingface.co/ggml-org/VoxCPM2-GGUF", "sha256": "2d0be367461d11e12a8544487491936a8f1d61d70d5313bb25dd50a4693be2ee", "size": 2007741504, "licence": "Apache-2.0", "status": "manual-acquisition-only"},
 "fihria": {"status": "BLOCKED: exact approved revision hash/licence required"},
 "whisper": {"status": "BLOCKED: exact approved revision hash/licence required"},
}
NAME = re.compile(r"^[a-z][a-z0-9-]*$")
def home():
    if os.name == "nt": return Path(os.environ.get("APPDATA", Path.home())) / "media-studio"
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    cur = base.absolute()
    while True:
        if cur.is_symlink(): raise SystemExit(f"config ancestor symlink rejected {cur}")
        if cur.parent == cur: break
        cur = cur.parent
    return base / "media-studio"
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def check_profile(p):
    if p != "full" and (not NAME.match(p) or p not in PROFILES): raise SystemExit(f"invalid profile {p!r}")
    return list(PROFILES) if p == "full" else [p]
def fingerprint(profile):
    h = hashlib.sha256(platform.python_version().encode())
    for r in PROFILES[profile]["req"]: h.update((ROOT / r).read_bytes())
    return h.hexdigest()[:16]
def doctor():
    cfg = home() / "config.json"
    ram = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"): ram = int(line.split()[1]) * 1024
    except Exception: pass
    return {"os": platform.system(), "python": platform.python_version(),
      "cpu_count": os.cpu_count(), "ram_bytes": ram,
      "storage_free_bytes": shutil.disk_usage(ROOT).free,
      "ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe")),
      "nvidia_smi_present": bool(shutil.which("nvidia-smi")),
      "compute": "cpu", "gpu": "unverified (executable presence is not GPU proof)",
      "windows": "unverified" if os.name != "nt" else "current-unverified-ci",
      "config": "configured/not verified" if cfg.exists() else "not configured",
      "profiles": {k: {"desc": v["desc"], "req": v["req"]} for k, v in PROFILES.items()},
      "models": MODELS}
def plan(profile):
    names = check_profile(profile)
    return {"profile": profile, "expands_to": names,
      "generations": {n: str(home()/"venvs"/n/("gen-"+fingerprint(n))) for n in names},
      "note": "report-only plan; install requires explicit --apply; full = independent per-profile venvs"}
def _pointer(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def install_one(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def _install_one_locked(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def rollback(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def safe_rel(rel):
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel:
        raise ValueError(f"unsafe path {rel!r}")
    for part in rel.split("/"):
        if part.rstrip(" .") != part or part.split(".")[0].upper() in {"CON","PRN","AUX","NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", part.split(".")[0].upper()):
            raise ValueError(f"reserved path {rel!r}")
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts or rel.startswith("//"): raise ValueError(f"unsafe path {rel!r}")
    return p
def load_manifest(mp):
    mp = Path(mp)
    if mp.is_symlink(): raise ValueError("manifest symlink rejected")
    man = json.loads(mp.read_text())
    if not isinstance(man, dict) or not isinstance(man.get("files"), list): raise ValueError("bad manifest")
    seen = set()
    for e in man["files"]:
        if not isinstance(e, dict): raise ValueError("bad entry")
        rel = safe_rel(e.get("path")); key = str(rel).lower()
        if key in seen: raise ValueError(f"duplicate/case-collision {rel}")
        seen.add(key)
        if isinstance(e.get("size"), bool) or not isinstance(e.get("size"), int) or e["size"] < 0:
            raise ValueError("bad size")
        if not re.fullmatch(r"[0-9a-f]{64}", e.get("sha256", "")): raise ValueError("bad sha256")
    return man
def _check_ancestors(root, rel=None):
    cur = Path(root).absolute()
    for part in reversed(cur.parts):
        if cur.is_symlink(): raise ValueError(f"ancestor symlink rejected {cur}")
        if cur.parent == cur: break
        cur = cur.parent
    if rel:
        cur = Path(root)
        for part in rel.parts[:-1]:
            cur = cur / part
            if cur.is_symlink(): raise ValueError(f"ancestor symlink rejected {cur}")
def verify_manifest(mp, root, man=None):
    man = man if man is not None else load_manifest(mp); root = Path(root); out = []
    for e in man["files"]:
        rel = safe_rel(e["path"]); _check_ancestors(root, rel); f = root / rel
        if f.is_symlink(): raise ValueError(f"symlink rejected {rel}")
        if not f.is_file() or f.stat().st_size != e["size"] or sha256(f) != e["sha256"]:
            raise ValueError(f"verify failed {rel}")
        out.append({"path": str(rel), "ok": True})
    return out
def _rename_noreplace(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def restore(*a, **k):
    raise SystemExit('disabled in read-only phase 1')

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv: argv = ["doctor"]  # report-only default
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
    elif x.cmd == "install":
        if x.apply: raise SystemExit("install --apply disabled in read-only phase 1; not yet validated")
        r = plan(x.profile)
    elif x.cmd == "rollback": raise SystemExit("rollback disabled in read-only phase 1")
    elif x.cmd == "verify": r = verify_manifest(x.manifest, x.src)
    else: raise SystemExit("restore disabled in read-only phase 1; verify only")
    print(json.dumps(r, indent=2)); return 0
if __name__ == "__main__": raise SystemExit(main())
