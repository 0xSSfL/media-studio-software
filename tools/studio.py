#!/usr/bin/env python3
"""Studio portability Phase 1 (revised): report-only doctor/plan default,
per-profile immutable generation venvs (never relocated), atomic active
pointer, strict recovery. Stdlib only, no provider calls/upgrades/system installs."""
import argparse, contextlib, ctypes, errno, stat, hashlib, json, os, platform, re, shutil, subprocess, sys, tempfile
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
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as e:
        raise SystemExit(f"cannot stat {p}: {e}")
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
GEN_NAME=re.compile(r"^gen-[a-z0-9][a-z0-9-]*$")
def _open_dir_nofollow(path):
    """Open absolute dir descriptor-relative, O_NOFOLLOW each component."""
    if os.name=="nt" or not hasattr(os,"O_NOFOLLOW"): raise SystemExit("descriptor-relative no-follow unsupported; fail closed")
    parts=Path(path).absolute().parts; fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY)
    try:
        for part in parts[1:]:
            nfd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd); os.close(fd); fd=nfd
    except BaseException: os.close(fd); raise
    return fd
def _read_regular_nofollow(path):
    assert_safe_components(path)
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise SystemExit(f"not regular file {path}")
        chunks=[]
        while True:
            c=os.read(fd,1<<20)
            if not c: break
            chunks.append(c)
        return b"".join(chunks)
    finally: os.close(fd)
def _validate_pointer_obj(cur):
    if not isinstance(cur,dict) or set(cur)-{"generation","previous"}: raise SystemExit("malformed pointer schema")
    if not GEN_NAME.match(cur.get("generation") or ""): raise SystemExit("malformed pointer generation")
    if cur.get("previous") is not None and not GEN_NAME.match(cur["previous"]): raise SystemExit("malformed pointer previous")
    return cur
def _read_pointer(ptr):
    if _is_reparse(ptr): raise SystemExit("pointer symlink rejected")
    assert_safe_components(ptr.parent)
    try: cur=json.loads(_read_regular_nofollow(ptr))
    except SystemExit: raise
    except Exception: raise SystemExit("malformed pointer")
    return _validate_pointer_obj(cur)
def _validate_receipt(gen, profile):
    assert_safe_components(gen)
    rp=gen/"receipt.json"
    if _is_reparse(rp): raise SystemExit("receipt symlink rejected")
    try: rec=json.loads(_read_regular_nofollow(rp))
    except SystemExit: raise
    except Exception: raise SystemExit("receipt invalid")
    if not isinstance(rec,dict) or rec.get("profile")!=profile: raise SystemExit("receipt profile mismatch")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*",rec.get("fingerprint") or ""): raise SystemExit("receipt fingerprint invalid")
    if not isinstance(rec.get("python"),str): raise SystemExit("receipt python invalid")
    req=rec.get("requirements")
    if not isinstance(req,dict) or any(not isinstance(k,str) or not re.fullmatch(r"[0-9a-f]{64}",v or "") for k,v in req.items()):
        raise SystemExit("receipt requirements invalid")
    return rec
def _venv_python(gen):
    """Approved venv symlink policy: bin/python may symlink ONLY to the
    running interpreter (sys.executable/base) or inside the generation."""
    assert_safe_components(gen)
    venv=gen/"venv"
    if _is_reparse(venv): raise SystemExit("venv symlink rejected")
    bindir=venv/("Scripts" if os.name=="nt" else "bin")
    if _is_reparse(bindir): raise SystemExit("venv bin symlink rejected")
    if _is_reparse(venv/"pyvenv.cfg"): raise SystemExit("pyvenv.cfg symlink rejected")
    py=bindir/("python.exe" if os.name=="nt" else "python")
    if not os.path.lexists(py): raise SystemExit("venv python missing")
    resolved=Path(os.path.realpath(py))
    allowed={Path(os.path.realpath(sys.executable)),Path(os.path.realpath(getattr(sys,"_base_executable",sys.executable)))}
    if resolved not in allowed and gen.resolve() not in resolved.parents:
        raise SystemExit(f"venv python resolves outside approved runtime {resolved}")
    return py
def _identity(path):
    st=os.lstat(path); return (st.st_dev, st.st_ino)
def _assert_identity(path, ident, what):
    if _is_reparse(path): raise SystemExit(f"{what} replaced by symlink/reparse; fail closed, nothing moved/executed")
    try: now=_identity(path)
    except OSError: raise SystemExit(f"{what} vanished/replaced; fail closed")
    if now!=ident: raise SystemExit(f"{what} identity changed (concurrent replacement); fail closed, nothing moved/executed")
def _validate_venv_health(gen):
    """Structural, descriptor-relative venv health check. Executes NOTHING
    from the generation, so a post-validation path swap cannot run outside
    code. Fail closed where no-follow descriptors are unsupported."""
    _mutation_guard()
    gen_fd=_open_dir_nofollow(gen)
    try:
        venv_fd=os.open("venv",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=gen_fd)
        try:
            cfg=os.stat("pyvenv.cfg",dir_fd=venv_fd,follow_symlinks=False)
            if not stat.S_ISREG(cfg.st_mode): raise SystemExit("pyvenv.cfg not regular; active unchanged")
            bin_fd=os.open("bin",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=venv_fd)
            try:
                py=os.stat("python",dir_fd=bin_fd,follow_symlinks=False)
                if stat.S_ISLNK(py.st_mode):
                    target=os.readlink("python",dir_fd=bin_fd)
                    resolved=Path(os.path.realpath(gen/"venv"/"bin"/target)) if not os.path.isabs(target) else Path(os.path.realpath(target))
                    allowed={Path(os.path.realpath(sys.executable)),Path(os.path.realpath(getattr(sys,"_base_executable",sys.executable)))}
                    if resolved not in allowed and Path(gen).resolve() not in resolved.parents:
                        raise SystemExit("venv python symlink outside approved runtime; active unchanged")
                elif not stat.S_ISREG(py.st_mode): raise SystemExit("venv python not regular; active unchanged")
            finally: os.close(bin_fd)
            lib_fd=os.open("lib",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=venv_fd)
            try:
                ok=False
                for name in os.listdir(lib_fd):
                    if not re.fullmatch(r"python3\.\d+",name): continue
                    try:
                        sp=os.open(f"{name}/site-packages/pip",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=lib_fd)
                    except OSError: continue
                    try:
                        init=os.stat("__init__.py",dir_fd=sp,follow_symlinks=False)
                        ok=stat.S_ISREG(init.st_mode)
                    finally: os.close(sp)
                    if ok: break
                if not ok: raise SystemExit("venv pip package missing; active unchanged")
            finally: os.close(lib_fd)
        finally: os.close(venv_fd)
    finally: os.close(gen_fd)
def _renameat2_noreplace(parent_fd, src_name, dest_name):
    """Atomic no-clobber rename via named libc renameat2 (no syscall number)."""
    if platform.system()!="Linux": raise SystemExit("atomic no-replace publish unsupported; fail closed")
    libc=ctypes.CDLL(None,use_errno=True)
    fn=getattr(libc,"renameat2",None)
    if fn is None: raise SystemExit("renameat2 unavailable; fail closed")
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    fn.restype=ctypes.c_int
    if fn(parent_fd,os.fsencode(src_name),parent_fd,os.fsencode(dest_name),1)!=0:  # RENAME_NOREPLACE
        e=ctypes.get_errno(); raise OSError(e,os.strerror(e),dest_name)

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
    prev = _read_pointer(ptr)["generation"] if os.path.lexists(ptr) else None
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
    if os.path.lexists(receipt_p):
        try:
            r = _validate_receipt(gen, profile); _venv_python(gen)
        except SystemExit:
            r = None  # invalid/symlinked generation: never follow, build fresh below
        if r and r.get("fingerprint") == fp:
            ptr = home()/"venvs"/profile/"active.json"
            cur = _read_pointer(ptr) if os.path.lexists(ptr) else {}
            if cur.get("generation") != gen.name: _pointer(profile, gen.name)
            return {"profile": profile, "idempotent_skip": True, "generation": str(gen)}
    if os.path.lexists(gen):  # partial/invalid generation: never mutate, build fresh unique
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
    if not os.path.lexists(ptr): raise SystemExit("no active pointer")
    cur = _read_pointer(ptr)
    prev = cur.get("previous")
    if not prev or prev == cur.get("generation"): raise SystemExit("no genuine previous generation")
    gen = home() / "venvs" / profile / prev
    if _is_reparse(gen): raise SystemExit("previous generation symlink rejected; active unchanged")
    gen_ident=_identity(gen)
    rec = _validate_receipt(gen, profile)
    _venv_python(gen)  # policy validation only; generation code is never executed
    try: _validate_venv_health(gen)
    except OSError as e: raise SystemExit(f"previous venv health check failed ({e}); active unchanged")
    _assert_identity(gen, gen_ident, "previous generation")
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
    try: man = json.loads(_read_regular_nofollow(mp))
    except SystemExit as e: raise ValueError(str(e))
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
        if _is_reparse(f): raise ValueError(f"symlink rejected {rel}")
        try: data = _read_regular_nofollow(f)
        except (SystemExit, OSError) as ex: raise ValueError(f"verify failed {rel}: {ex}")
        if len(data) != e["size"] or hashlib.sha256(data).hexdigest() != e["sha256"]:
            raise ValueError(f"verify failed {rel}")
        out.append({"path": str(rel), "ok": True})
    return out
def _publish_noreplace(staging, dest):
    """Atomic no-clobber directory publish: renameat2(RENAME_NOREPLACE)
    descriptor-relative to dest parent. Dest appears complete or not at all;
    existing/concurrent dest fails EEXIST untouched. Fail closed elsewhere."""
    _mutation_guard()
    if Path(staging).parent != Path(dest).parent: raise SystemExit("staging/dest parent mismatch")
    assert_safe_components(dest.parent); assert_safe_components(staging)
    if _is_reparse(staging): raise SystemExit("staging symlink rejected")
    fd=_open_dir_nofollow(dest.parent)
    try: _renameat2_noreplace(fd, Path(staging).name, Path(dest).name)
    finally: os.close(fd)
def _quarantine(dest, expected_ident=None):
    """Move a just-published dest aside atomically; never delete it.
    Identity-bound: if dest was concurrently replaced, fail closed and
    move nothing (an unrelated owner's directory is never touched)."""
    fd=_open_dir_nofollow(dest.parent)
    try:
        if expected_ident is not None:
            st=os.stat(Path(dest).name,dir_fd=fd,follow_symlinks=False)
            if stat.S_ISLNK(st.st_mode) or (st.st_dev,st.st_ino)!=expected_ident:
                raise SystemExit("dest identity changed before quarantine; unrelated directory left untouched")
        for i in range(100):
            name=f".studio-quarantine-{os.getpid()}-{i}"
            try: _renameat2_noreplace(fd, Path(dest).name, name); return dest.parent/name
            except OSError as e:
                if e.errno!=errno.EEXIST: raise
        raise SystemExit("quarantine name unavailable")
    finally: os.close(fd)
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
        staging_ident=_identity(staging)
        _publish_noreplace(staging, dest); staging=None
        _assert_identity(dest, staging_ident, "published dest")
        try: verify_manifest(mp, dest, man)
        except BaseException:
            q=_quarantine(dest, staging_ident)
            raise SystemExit(f"post-publish verify failed; dest quarantined at {q}, not deleted")
        _assert_identity(dest, staging_ident, "published dest")
    except BaseException:
        if staging is not None and os.path.lexists(staging) and not _is_reparse(staging):
            shutil.rmtree(staging, ignore_errors=True)  # owned mkdtemp staging only
        raise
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
