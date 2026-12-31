"""Asset/tool path resolution for the imported Dot production modules.

Media is never in git. Point HOUMA_ASSETS at either layout:
  A) handoff/editable-project root:  <root>/art/... + <root>/houma-excellence/
  B) the cast tree itself:           <root>/production/renderer.py + assets-v2/
HOUMA_SOURCE is accepted as a legacy alias (handoff performance.py).
BLENDER_BIN overrides the blender executable lookup. No installs, ever:
a missing tool/asset is an honest error naming what is missing.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent          # packages/houma/dot
HOUMA_PKG = HERE.parent                          # packages/houma


def assets_root() -> Path | None:
    raw = os.environ.get("HOUMA_ASSETS") or os.environ.get("HOUMA_SOURCE")
    return Path(raw).expanduser() if raw else None


def _candidates():
    root = assets_root()
    if root:
        yield root
        yield root / "houma-excellence"
        yield root / "code/content-production/houma-excellence"
    yield HOUMA_PKG
    yield HOUMA_PKG.parent / "houma-excellence"


def cast_root() -> Path:
    """Directory holding production/renderer.py + assets-v2/ (registered cast)."""
    for q in _candidates():
        if (q / "production/renderer.py").is_file() and \
                (q / "assets-v2/manifest.json").is_file() and \
                any((q / "assets-v2").rglob("*.png")):
            return q
    raise FileNotFoundError(
        "Houma cast not found: set HOUMA_ASSETS to the houma-excellence tree "
        "(production/renderer.py + assets-v2/manifest.json) or to a root "
        "containing houma-excellence/. Media is not in git.")


def art_dir() -> Path:
    """Phase-2 art dir (Blender plates, anchors, atlas, cafe_maps)."""
    root = assets_root()
    if root:
        if (root / "art").is_dir() or not (root / "production").is_dir():
            return root / "art"
        return root.parent / "art"
    return HOUMA_PKG / "art"


def plate_path(name: str) -> Path:
    p = art_dir() / name
    if not p.is_file():
        raise FileNotFoundError(
            f"plate missing: {p} (Blender plates are not in git; restore "
            "assets under HOUMA_ASSETS/art or rebuild via cli.py plates)")
    return p


def blender_bin() -> str:
    raw = os.environ.get("BLENDER_BIN")
    if raw:
        if Path(raw).is_file() or shutil.which(raw):
            return raw
        raise FileNotFoundError(f"BLENDER_BIN={raw!r} is not an executable")
    found = shutil.which("blender")
    if not found:
        raise FileNotFoundError(
            "Blender not found: set BLENDER_BIN to a Blender 4.3+ executable "
            "(plate builders need Cycles; nothing is installed automatically)")
    return found
