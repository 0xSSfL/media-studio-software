#!/usr/bin/env python3
"""Scan files for secret patterns before committing.

Default mode scans the WORKING TREE content of tracked + untracked
(non-ignored) files, so uncommitted changes are checked. --staged scans
the index. Reports file + pattern name + count only, never matched values.
Exit 1 on any hit or restricted filename. Stdlib only, no network.
Usage: scan_secrets.py [--staged]
"""
import re, subprocess, sys
from pathlib import Path

PATTERNS = {
    "private_key_block": r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY",
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9_]{20,}",
    "openai_style_key": r"sk-[A-Za-z0-9_-]{20,}",
    "bearer_token": r"Bearer\s+[A-Za-z0-9._-]{20,}",
    "assigned_secret": r"(?i)(api[_-]?key|secret|password|passwd|access[_-]?token)"
                       r"\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']",
    "url_with_password": r"://[^/\s:@]+:[^/\s:@]+@",
    "google_api_key": r"AIza[0-9A-Za-z_-]{30,}",
    "jwt": r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "absolute_home_path": r"/home/[a-z][a-z0-9_-]*/",
    "email_address": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
}
RESTRICTED = re.compile(
    r"\.(db|sqlite|pem|key|zip|mp4|mov|mkv|webm|mp3|wav|onnx|bin|blend)$"
    r"|(^|/)(\.env|.*credentials.*|.*secret.*)$", re.IGNORECASE)
ALLOW = {"tools/scan_secrets.py", "SECURITY.md"}


def main():
    staged = "--staged" in sys.argv
    if staged:
        files = subprocess.check_output(
            ["git", "diff", "--cached", "--name-only"], text=True).splitlines()
    else:
        files = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            text=True).splitlines()
    hits = 0
    for f in files:
        if RESTRICTED.search(f) and f not in ALLOW:
            print(f"{f}: restricted filename"); hits += 1
        if staged:
            try:
                data = subprocess.check_output(["git", "show", f":{f}"],
                                               stderr=subprocess.DEVNULL)
            except subprocess.CalledProcessError:
                continue
        else:
            p = Path(f)
            if not p.is_file():
                continue
            data = p.read_bytes()
        text = data.decode("utf-8", "replace")
        for name, pat in PATTERNS.items():
            n = len(re.findall(pat, text))
            if n:
                print(f"{f}: {name} x{n}"); hits += n
    print(f"scanned {len(files)} {'staged' if staged else 'worktree'} files, "
          f"{len(PATTERNS)} patterns, hits={hits}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
