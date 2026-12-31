#!/usr/bin/env python3
"""Studio portability Phase 1 (revised): report-only doctor/plan default,
per-profile immutable generation venvs (never relocated), atomic active
pointer, strict recovery. Stdlib only, no provider calls/upgrades/system installs."""
import argparse, contextlib, stat, hashlib, json, os, platform, re, shutil, subprocess, sys, tempfile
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
def _is_reparse(p):
    try:
        st=os.lstat(p)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode): return True
    return bool(getattr(st,"st_file_attributes",0) & 0x400)  # Windows reparse point
def assert_safe_components(path):
    """Reject symlink/reparse at ANY existing component of absolute path."""
    cur=Path(path).absolute()
    chain=[]
    while True:
        chain.append(cur)
        if cur.parent==cur: break
        cur=cur.parent
    for c in reversed(chain):
        if _is_reparse(c): raise SystemExit(f"symlink/reparse component rejected {c}")
    return Path(path)
def home():
    if os.name=="nt":
        base=Path(os.environ.get("APPDATA",Path.home()))
    else:
        base=Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))
    return assert_safe_components(base/"media-studio")
def _mutation_guard():
    if os.name=="nt": raise SystemExit("Windows mutation unverified; fail closed (doctor/plan/verify available)")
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
def _pointer(profile, gen_name):
    d = assert_safe_components(home() / "venvs" / profile); d.mkdir(parents=True, exist_ok=True)
    assert_safe_components(d)
    ptr = d / "active.json"
    prev = json.loads(ptr.read_text())["generation"] if ptr.exists() else None
    if ptr.is_symlink(): raise SystemExit("pointer symlink rejected")
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".active-")
    with os.fdopen(fd, "w") as f: f.write(json.dumps({"generation": gen_name, "previous": prev}))
    os.replace(tmp, ptr)
    return prev
@contextlib.contextmanager
def _profile_lock(profile):
    _mutation_guard(); check_profile(profile)
    if profile=="full": raise SystemExit("lock per profile")
    lockdir=assert_safe_components(home()/"venvs"/profile); lockdir.mkdir(parents=True,exist_ok=True)
    assert_safe_components(lockdir)
    lock=lockdir/".install.lock"
    if _is_reparse(lock): raise SystemExit("lock symlink rejected")
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise SystemExit("profile lock held; concurrent apply/rollback refused")
    try: yield
    finally: os.close(fd); lock.unlink(missing_ok=True)
def install_one(profile):
    with _profile_lock(profile): return _install_one_locked(profile)
def _install_one_locked(profile):
    fp = fingerprint(profile); gen = home() / "venvs" / profile / ("gen-" + fp)
    receipt_p = gen / "receipt.json"
    if receipt_p.exists():
        r = json.loads(receipt_p.read_text())
        if r.get("fingerprint") == fp and (gen / "venv").exists():
            ptr = home()/"venvs"/profile/"active.json"
            cur = json.loads(ptr.read_text()) if ptr.exists() and not ptr.is_symlink() else {}
            if cur.get("generation") != gen.name: _pointer(profile, gen.name)
            return {"profile": profile, "idempotent_skip": True, "generation": str(gen)}
    if gen.exists():  # partial/invalid generation: never mutate, build fresh unique
        gen = gen.with_name(gen.name + "-" + tempfile.mktemp(dir=gen.parent).split("-")[-1])
    assert_safe_components(gen.parent); gen.mkdir(parents=True); assert_safe_components(gen)
    receipt_p = gen / "receipt.json"
    try:
        subprocess.run([sys.executable, "-m", "venv", str(gen / "venv")], check=True)
        py = gen / "venv" / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
        for r in PROFILES[profile]["req"]:
            subprocess.run([str(py), "-m", "pip", "install", "-r", str(ROOT / r)], check=True)
    except BaseException:
        shutil.rmtree(gen, ignore_errors=True); raise  # failed build: pointer untouched
    receipt = {"profile": profile, "fingerprint": fp,
               "requirements": {r: sha256(ROOT / r) for r in PROFILES[profile]["req"]},
               "python": platform.python_version()}
    receipt_p.write_text(json.dumps(receipt, indent=2))
    prev = _pointer(profile, gen.name)
    return {"profile": profile, "generation": str(gen), "previous": prev, "receipt": receipt}
def rollback(profile):
    with _profile_lock(profile): return _rollback_locked(profile)
def _rollback_locked(profile):
    check_profile(profile)
    if profile == "full": raise SystemExit("rollback per profile, not full")
    ptr = home() / "venvs" / profile / "active.json"
    if not ptr.exists(): raise SystemExit("no active pointer")
    if ptr.is_symlink(): raise SystemExit("pointer symlink rejected")
    try: cur = json.loads(ptr.read_text())
    except Exception: raise SystemExit("malformed pointer")
    prev = cur.get("previous")
    if not prev or prev == cur.get("generation"): raise SystemExit("no genuine previous generation")
    if not prev or not NAME.match(prev.replace("gen-", "g")): raise SystemExit("no valid previous generation")
    gen = home() / "venvs" / profile / prev
    try: rec = json.loads((gen / "receipt.json").read_text())
    except Exception: raise SystemExit("previous receipt invalid; active unchanged")
    py = gen/"venv"/("Scripts" if os.name=="nt" else "bin")/("python.exe" if os.name=="nt" else "python")
    if rec.get("profile") != profile or not rec.get("fingerprint") or not py.exists():
        raise SystemExit("previous generation not usable; active unchanged")
    if subprocess.run([str(py), "-m", "pip", "--version"], capture_output=True).returncode != 0:
        raise SystemExit("previous pip check failed; active unchanged")
    fd, tmp = tempfile.mkstemp(dir=ptr.parent, prefix=".active-")
    with os.fdopen(fd, "w") as f: f.write(json.dumps({"generation": prev, "previous": cur["generation"]}))
    os.replace(tmp, ptr)
    return {"rolled_back": profile, "active": prev}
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
    try: assert_safe_components(mp)
    except SystemExit as e: raise ValueError(str(e))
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
def _publish_noreplace(staging, dest):
    """Portable: exclusive mkdir claim, move entries, rollback-remove owned dest on failure."""
    assert_safe_components(dest.parent)
    dest.mkdir()  # exclusive claim; concurrent/existing dest fails, no clobber
    try:
        for entry in sorted(staging.iterdir()):
            os.rename(entry, dest/entry.name)
        staging.rmdir()
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True); raise
def restore(mp, src, dest):
    _mutation_guard()
    dest = Path(dest); assert_safe_components(dest.parent); assert_safe_components(Path(src))
    if dest.exists() or _is_reparse(dest): raise SystemExit("dest exists; overwrite rejected")
    man = load_manifest(mp); verify_manifest(mp, src, man)
    dest.parent.mkdir(parents=True, exist_ok=True); assert_safe_components(dest.parent)
    staging = Path(tempfile.mkdtemp(prefix=".studio-staging-", dir=dest.parent))
    try:
        for e in man["files"]:
            rel = safe_rel(e["path"]); (staging / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(src) / rel, staging / rel)
        verify_manifest(mp, staging, man)
        _publish_noreplace(staging, dest)
        verify_manifest(mp, dest, man)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True); raise
    return {"restored": str(dest), "files": len(man["files"]), "original_kept": str(src)}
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
        r = [install_one(n) for n in check_profile(x.profile)] if x.apply else plan(x.profile)
    elif x.cmd == "rollback": r = rollback(x.profile)
    elif x.cmd == "verify": r = verify_manifest(x.manifest, x.src)
    else: r = restore(x.manifest, x.src, x.dest)
    print(json.dumps(r, indent=2)); return 0
if __name__ == "__main__": raise SystemExit(main())
