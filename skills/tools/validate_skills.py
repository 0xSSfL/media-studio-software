#!/usr/bin/env python3
"""Validate Studio skills: frontmatter, required sections, index coverage.

Stdlib only. Exit 1 with reasons on failure.
"""
import re
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REQUIRED_SECTIONS = ("## ",)  # at least one workflow/rules section
MIN_DESCRIPTION = 60


def check_skill(path: Path) -> list[str]:
    errors = []
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return [f"{path}: missing YAML frontmatter"]
    end = text.find("\n---\n", 4)
    if end == -1:
        return [f"{path}: unterminated frontmatter"]
    front = text[4:end]
    name = re.search(r"^name:\s*(\S+)\s*$", front, re.M)
    desc = re.search(r"^description:\s*(.+)$", front, re.M)
    if not name:
        errors.append(f"{path}: missing name")
    elif name.group(1) != path.parent.name:
        errors.append(f"{path}: name '{name.group(1)}' != folder '{path.parent.name}'")
    if not desc or len(desc.group(1)) < MIN_DESCRIPTION:
        errors.append(f"{path}: description missing or < {MIN_DESCRIPTION} chars (activation condition)")
    body = text[end + 5:]
    if not any(s in body for s in REQUIRED_SECTIONS):
        errors.append(f"{path}: no sections in body")
    if "acceptance" not in body.lower() and path.parent.name != "clipping":
        errors.append(f"{path}: no acceptance criteria")
    return errors


def main() -> int:
    skill_files = sorted(SKILLS_DIR.glob("*/SKILL.md"))
    if not skill_files:
        print("no skills found", file=sys.stderr)
        return 1
    errors: list[str] = []
    for f in skill_files:
        errors += check_skill(f)
    index = (SKILLS_DIR / "README.md").read_text(encoding="utf-8")
    for f in skill_files:
        if f.parent.name not in index:
            errors.append(f"skills/README.md: '{f.parent.name}' not in index")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"skills OK: {len(skill_files)} ({', '.join(f.parent.name for f in skill_files)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
