#!/usr/bin/env python3
"""Scan tracked (or staged) files for secret patterns before committing.

Reports file + pattern name + count only — never the matched value.
Exit 1 on any hit or restricted filename. Stdlib only, no network.
Usage: scan_secrets.py [--staged]
"""
import re, subprocess, sys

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
    "absolute_home_path": r"/home/[a-z][a-z0-9_-]*/",
    "email_address": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
}
RESTRICTED = re.compile(r"\.(db|sqlite|pem|key|zip)$|(^|/)(\.env|.*credentials.*|.*secret.*)$")


def main():
    staged = "--staged" in sys.argv
    cmd = ["git", "diff", "--cached", "--name-only"] if staged else ["git", "ls-files"]
    files = subprocess.check_output(cmd, text=True).splitlines()
    hits = 0
    for f in files:
        if RESTRICTED.search(f) and not f.endswith("scan_secrets.py"):
            print(f"{f}: restricted filename"); hits += 1
        ref = f":{f}" if staged else f"HEAD:{f}"
        try:
            data = subprocess.check_output(["git", "show", ref],
                                           stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            continue  # newly added, not in HEAD yet — use --staged pre-commit
        text = data.decode("utf-8", "replace")
        for name, pat in PATTERNS.items():
            n = len(re.findall(pat, text))
            if n:
                print(f"{f}: {name} x{n}"); hits += n
    print(f"scanned {len(files)} {'staged' if staged else 'tracked'} files, "
          f"{len(PATTERNS)} patterns, hits={hits}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
