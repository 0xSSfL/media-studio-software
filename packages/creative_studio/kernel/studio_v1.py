#!/usr/bin/env python3
"""Creative Studio kernel (stdlib only).

Non-destructive consolidation layer: loads registries, verifies that
registered implementation/asset paths still exist, looks up capabilities,
adapts an external scene-method selector (subprocess, never copied),
structurally validates production manifests, and loads a benchmark
registry if present.

Paths in the shipped example registries are either package-relative
(files shipped in this package, exists=true) or placeholders such as
${STUDIO_ROOT}/... for material external to the package (exists=null:
unverified in this checkout, never drift). Placeholder roots resolve
from the environment variable of the same name, else from a JSON config
file named by CREATIVE_STUDIO_CONFIG (see config.example.json: keys are
the lower-case root names, e.g. "studio_root"). In a live registry copy,
set exists true/false on external entries to enable drift detection.

It never renders, spends, publishes, installs, or moves files.

CLI:
  python3 studio_v1.py verify
  python3 studio_v1.py capabilities [--json]
  python3 studio_v1.py capability <id>
  python3 studio_v1.py validate-manifest <path>
  python3 studio_v1.py select <tags...>        (adapter to select_method.py)
  python3 studio_v1.py benchmarks
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # <package>/kernel
PACKAGE_ROOT = HERE.parent                      # <package>
V1_ROOT = PACKAGE_ROOT                          # back-compat alias
REGISTRIES = PACKAGE_ROOT / "registries"
PLACEHOLDER_ROOTS = ("STUDIO_ROOT", "YOUSSEF_ROOT", "SKILLS_ROOT",
                     "TOOLS_ROOT", "WORKSPACE_ROOT", "HOME")


def _config_roots() -> dict:
    """Roots from the JSON config named by CREATIVE_STUDIO_CONFIG, if any."""
    cfg = os.environ.get("CREATIVE_STUDIO_CONFIG")
    if not cfg:
        return {}
    try:
        data = json.loads(Path(cfg).expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    roots = data.get("roots", data) if isinstance(data, dict) else {}
    return {k.upper(): v for k, v in roots.items() if isinstance(v, str)}


def root_value(name: str) -> str | None:
    """Resolve a placeholder root: environment first, then config file."""
    return os.environ.get(name) or _config_roots().get(name)


def selector_path() -> Path | None:
    """External scene-method selector: STUDIO_SELECTOR env/config, else
    ${STUDIO_ROOT}/experiments/.../select_method.py when STUDIO_ROOT set."""
    explicit = root_value("STUDIO_SELECTOR")
    if explicit:
        return Path(explicit).expanduser()
    studio = root_value("STUDIO_ROOT")
    if studio:
        return (Path(studio).expanduser() / "experiments"
                / "autonomous-studio-rnd-2026-12-23" / "consolidation"
                / "select_method.py")
    return None


# Back-compat name; may be None when no external studio is configured.
SELECTOR = selector_path()

STATUSES = {"operational", "consolidation", "blocked", "proposal"}
RIGHTS_STATUSES = {"cleared", "conditional", "unverified", "blocked", "not-applicable"}

# Dimensional status (v1.1, owner correction 2026-12-23): the top-level
# `status` is a backward-compatible rollup only. Engineering capability,
# preview validation, asset quality, rendering capacity, rights readiness
# and production readiness are judged separately, each with scope+evidence.
# A failed hero/asset/sub-route scopes to a dimension exception; it must
# never be promoted to whole-engine `blocked` (e.g. EP004 hero FAIL does
# not block character-3d-animation engineering/preview work).
DIMENSION_NAMES = ("engineering_capability", "preview_validation",
                   "asset_quality", "rendering_capacity",
                   "rights_readiness", "production_readiness")
DIMENSION_LEVELS = {"operational", "preview", "conditional", "consolidation",
                    "cleared", "unverified", "not-ready", "fail", "blocked",
                    "proposal", "not-applicable", "unknown"}
USABLE_ENGINEERING_LEVELS = {"operational", "preview", "conditional",
                             "consolidation"}


_PLACEHOLDER = re.compile(r"^\$\{([A-Z_]+)\}(?:/(.*))?$", re.DOTALL)


def resolve_path(raw: str) -> Path:
    """Resolve a registry path.

    ${NAME}/rest resolves via root_value(NAME); an unset root resolves
    under <package>/.external/NAME/rest (absent by construction, so an
    exists=null entry is unverified, not drift). Absolute and ~/ paths
    pass through; anything else is package-relative.
    """
    m = _PLACEHOLDER.match(raw)
    if m:
        name, rest = m.group(1), m.group(2) or ""
        # expand any nested ${NAME} segments in rest (e.g.
        # ${STUDIO_ROOT}/${YOUSSEF_ROOT}/x) so configured roots resolve
        def _expand(mm):
            r = root_value(mm.group(1))
            return str(Path(r).expanduser()) if r else str(PACKAGE_ROOT / ".external" / mm.group(1))
        rest = re.sub(r"\$\{([A-Z_]+)\}", _expand, rest)
        root = root_value(name)
        base = Path(root).expanduser() if root else PACKAGE_ROOT / ".external" / name
        return base / rest if rest else base
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (PACKAGE_ROOT / p)


def _load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def load_registries(registries_dir: Path | None = None) -> dict:
    """Load capabilities/assets/format-packs registries. Missing -> empty."""
    base = Path(registries_dir) if registries_dir else REGISTRIES
    out = {}
    for name in ("capabilities", "assets", "format-packs"):
        f = base / f"{name}.json"
        out[name.replace("-", "_")] = _load_json(f) if f.is_file() else {}
    return out


def list_capabilities(registries: dict | None = None) -> list[dict]:
    reg = registries if registries is not None else load_registries()
    return list(reg.get("capabilities", {}).get("capabilities", []))


CAPABILITY_ALIASES = {
    "animation-3d": "character-3d-animation",
    "ai-visual-hybrid": "ai-imagery-video-hybrid",
    "motion-design-science": "motion-design-science-typography",
    "audio-darija": "audio-darija-music",
}


def get_capability(cap_id: str, registries: dict | None = None) -> dict | None:
    cap_id = CAPABILITY_ALIASES.get(cap_id, cap_id)
    for cap in list_capabilities(registries):
        if cap.get("id") == cap_id:
            return cap
    return None


def _path_entries(obj: dict):
    for entry in obj.get("implementation_paths", []) or []:
        if isinstance(entry, dict) and entry.get("path"):
            yield entry
    if obj.get("path"):
        yield {"path": obj["path"], "exists": obj.get("exists")}


def validate_status_dimensions(dimensions, owner: str = "?") -> list[str]:
    """Validate one status_dimensions object; absent is OK (back-compat).

    Registry completeness (all six dimensions on every live entry) is
    enforced by tests, not here, so old manifests/proofs still validate.
    """
    errors = []
    if dimensions is None:
        return errors
    if not isinstance(dimensions, dict):
        return [f"{owner}.status_dimensions must be an object"]
    for name, dim in dimensions.items():
        where = f"{owner}.status_dimensions.{name}"
        if name not in DIMENSION_NAMES:
            errors.append(f"{where}: unknown dimension "
                          f"(known: {sorted(DIMENSION_NAMES)})")
            continue
        if not isinstance(dim, dict):
            errors.append(f"{where} must be an object")
            continue
        for field in ("level", "scope", "evidence"):
            if not dim.get(field):
                errors.append(f"{where} missing required field: {field}")
        if dim.get("level") and dim["level"] not in DIMENSION_LEVELS:
            errors.append(f"{where} unknown level: {dim['level']!r}")
        for i, exc in enumerate(dim.get("exceptions") or []):
            ewhere = f"{where}.exceptions[{i}]"
            if not isinstance(exc, dict):
                errors.append(f"{ewhere} must be an object")
                continue
            for field in ("level", "scope", "evidence"):
                if not exc.get(field):
                    errors.append(f"{ewhere} missing required field: {field}")
            if exc.get("level") and exc["level"] not in DIMENSION_LEVELS:
                errors.append(f"{ewhere} unknown level: {exc['level']!r}")
    return errors



SOURCE_KINDS = {"original", "licensed", "authorized", "campaign",
                "public-domain", "unknown"}
OUTCOME_DECISIONS = {"pending", "scale", "iterate", "park", "reject"}


def _nonneg_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and value >= 0


def _nonneg_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) \
        and value >= 0


def _validate_money(value, where: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{where} must be an object with amount+currency"]
    errors = []
    if not _nonneg_number(value.get("amount")):
        errors.append(f"{where}.amount must be a number >= 0")
    cur = value.get("currency")
    if not (isinstance(cur, str) and len(cur) == 3 and cur.isupper()):
        errors.append(f"{where}.currency must be a 3-letter code")
    return errors


def validate_originality_cost_outcome(manifest: dict) -> list[str]:
    """Optional lightweight originality/provenance + cost/outcome blocks.

    Owner-approved 2026-12-24, inside the existing production manifest
    (no separate subsystem). Absent blocks are OK for back-compat.
    Estimated revenue is never income; only revenue_withdrawn counts.
    A publishable/published manifest may not rest on declared unknown-kind
    or unverified/blocked sources (absent/empty originality stays valid
    for back-compat; declaring sources is a production discipline).
    """
    errors = []
    publishable = manifest.get("status") in ("publishable", "published")

    orig = manifest.get("originality")
    if orig is not None:
        if not isinstance(orig, dict):
            errors.append("originality must be an object")
        else:
            sources = orig.get("sources") or []
            if not isinstance(sources, list):
                errors.append("originality.sources must be a list")
                sources = []
            for i, src in enumerate(sources):
                where = f"originality.sources[{i}]"
                if not isinstance(src, dict):
                    errors.append(f"{where} must be an object")
                    continue
                for field in ("id", "kind", "rights_status"):
                    if not src.get(field):
                        errors.append(f"{where} missing required field: {field}")
                if src.get("kind") and src["kind"] not in SOURCE_KINDS:
                    errors.append(f"{where} unknown kind: {src['kind']!r}")
                if src.get("rights_status") and \
                        src["rights_status"] not in RIGHTS_STATUSES:
                    errors.append(f"{where} unknown rights_status: "
                                  f"{src['rights_status']!r}")
                if publishable and (src.get("kind") == "unknown" or
                                    src.get("rights_status") in
                                    ("unverified", "blocked")):
                    errors.append(
                        f"{where} kind/rights not cleared but manifest "
                        f"claims {manifest.get('status')}")

    cost = manifest.get("production_cost")
    if cost is not None:
        if not isinstance(cost, dict):
            errors.append("production_cost must be an object")
        else:
            for field in ("owner_minutes", "agent_minutes", "cpu_minutes"):
                if field in cost and not _nonneg_number(cost[field]):
                    errors.append(f"production_cost.{field} must be >= 0")
            if "agent_tokens" in cost and \
                    not _nonneg_int(cost["agent_tokens"]):
                errors.append("production_cost.agent_tokens must be an "
                              "integer >= 0")
            cash = cost.get("cash") or []
            if not isinstance(cash, list):
                errors.append("production_cost.cash must be a list")
            else:
                for i, item in enumerate(cash):
                    where = f"production_cost.cash[{i}]"
                    errors += _validate_money(item, where)
                    if isinstance(item, dict) and not item.get("what"):
                        errors.append(f"{where} missing required field: what")

    outcome = manifest.get("outcome")
    if outcome is not None:
        if not isinstance(outcome, dict):
            errors.append("outcome must be an object")
        else:
            for field in ("views_public", "views_engaged"):
                if field in outcome and not _nonneg_int(outcome[field]):
                    errors.append(f"outcome.{field} must be an integer >= 0")
            if "measured_at" in outcome and \
                    not isinstance(outcome["measured_at"], str):
                errors.append("outcome.measured_at must be a date string")
            for field in ("revenue_estimated", "revenue_withdrawn"):
                if field in outcome:
                    errors += _validate_money(outcome[field],
                                              f"outcome.{field}")
            if outcome.get("decision") and \
                    outcome["decision"] not in OUTCOME_DECISIONS:
                errors.append(f"outcome unknown decision: "
                              f"{outcome['decision']!r}")
            if "revenue_withdrawn" in outcome and \
                    not outcome.get("measured_at"):
                errors.append("outcome.revenue_withdrawn requires "
                              "measured_at (withdrawn money is dated)")
    return errors


def validate_registry_status(registries: dict | None = None) -> list[str]:
    """Dimensional-status consistency across registries.

    Enforces the owner correction: whole-capability/pack `blocked` is
    invalid while a usable engineering dimension exists (scope the block
    to the failing dimension/exception instead), and rights_readiness
    mirrors rights.status where both are present.
    """
    reg = registries if registries is not None else load_registries()
    errors = []
    groups = [("capability", c) for c in list_capabilities(reg)]
    groups += [("asset", a) for a in reg.get("assets", {}).get("assets", [])]
    groups += [("format_pack", p)
               for p in reg.get("format_packs", {}).get("format_packs", [])]
    for kind, obj in groups:
        owner = f"{kind}:{obj.get('id', '?')}"
        dims = obj.get("status_dimensions")
        errors += validate_status_dimensions(dims, owner)
        if not isinstance(dims, dict):
            continue
        eng = (dims.get("engineering_capability") or {}).get("level")
        if obj.get("status") == "blocked" and eng in USABLE_ENGINEERING_LEVELS:
            errors.append(
                f"{owner}: whole-entry status=blocked contradicts usable "
                f"engineering_capability={eng}; scope the block to the "
                f"failing dimension/exception instead")
        rights = (obj.get("rights") or {}).get("status")
        rr = (dims.get("rights_readiness") or {}).get("level")
        if rights and rr and rights != rr:
            errors.append(f"{owner}: rights_readiness={rr!r} does not "
                          f"mirror rights.status={rights!r}")
    return errors


def verify_paths(registries: dict | None = None) -> dict:
    """Check every registered path against disk; report drift, never fix it.

    A path registered exists=true but absent on disk (or vice versa) is
    drift. Paths honestly registered exists=false are 'labelled missing',
    not failures.
    """
    reg = registries if registries is not None else load_registries()
    checked, drift, labelled_missing, unverified_external = [], [], [], []
    groups = [("capability", c) for c in list_capabilities(reg)]
    groups += [("asset", a) for a in reg.get("assets", {}).get("assets", [])]
    for kind, obj in groups:
        for entry in _path_entries(obj):
            raw = entry["path"]
            actual = resolve_path(raw).exists()
            declared = entry.get("exists")
            rec = {"kind": kind, "owner": obj.get("id"), "path": raw,
                   "declared_exists": declared, "actual_exists": actual}
            checked.append(rec)
            if declared is None:
                # Example-registry external entry: unverified here.
                unverified_external.append(rec)
            elif declared is False and not actual:
                labelled_missing.append(rec)
            elif bool(declared) != actual:
                drift.append(rec)
    status_errors = validate_registry_status(reg)
    return {"checked": len(checked), "drift": drift,
            "labelled_missing": labelled_missing,
            "unverified_external": unverified_external,
            "status_dimension_errors": status_errors,
            "ok": not drift and not status_errors}


def select_method(tags: list[str], selector: Path | None = None) -> dict:
    """Adapter: invoke the external selector CLI; do not reimplement it."""
    selector = Path(selector) if selector else selector_path()
    if selector is None or not selector.is_file():
        return {"ok": False, "error": "selector not configured/found: set "
                "STUDIO_SELECTOR or STUDIO_ROOT (see config.example.json)"}
    proc = subprocess.run(
        [sys.executable, str(selector), "--json", *tags],
        capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        return {"ok": False, "exit_code": proc.returncode,
                "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    try:
        return {"ok": True, "result": json.loads(proc.stdout)}
    except json.JSONDecodeError:
        return {"ok": False, "error": "selector returned non-JSON",
                "stdout": proc.stdout.strip()}


def load_benchmarks() -> dict:
    """Load a benchmark registry if present (owned by the benchmark team).

    Graceful when absent: returns present=False instead of raising.
    """
    candidates = [REGISTRIES / "benchmarks.json",
                  PACKAGE_ROOT / "benchmarks" / "benchmarks.json",
                  PACKAGE_ROOT / "benchmarks" / "registry.json"]
    for f in candidates:
        if f.is_file():
            data = _load_json(f)
            records = data.get("benchmarks", data) if isinstance(data, dict) else data
            try:
                shown = str(f.relative_to(PACKAGE_ROOT))
            except ValueError:
                shown = f.name
            return {"present": True, "path": shown,
                    "count": len(records) if isinstance(records, list) else None,
                    "benchmarks": records}
    return {"present": False, "path": None, "count": 0, "benchmarks": [],
            "note": "no benchmark registry found yet (separate team deliverable)"}


def validate_manifest(manifest, registries: dict | None = None) -> dict:
    """Lightweight structural validation (no external jsonschema dependency).

    Mirrors contracts/production-manifest.schema.json required fields and
    cross-checks format-pack / capability references against registries.
    Accepts a dict or a path to a JSON file.
    """
    errors, warnings = [], []
    if isinstance(manifest, (str, Path)):
        p = Path(manifest)
        if not p.is_file():
            return {"ok": False, "errors": [f"manifest not found: {p}"], "warnings": []}
        try:
            manifest = _load_json(p)
        except json.JSONDecodeError as exc:
            return {"ok": False, "errors": [f"invalid JSON: {exc}"], "warnings": []}
    if not isinstance(manifest, dict):
        return {"ok": False, "errors": ["manifest must be a JSON object"], "warnings": []}

    for field in ("schema_version", "id", "title", "format_pack", "status", "scenes"):
        if field not in manifest:
            errors.append(f"missing required field: {field}")
    if manifest.get("status") not in (None, "example", "planned", "in-production",
                                      "qa", "owner-gate", "publishable", "published", "parked"):
        errors.append(f"unknown status: {manifest.get('status')!r}")
    if manifest.get("status") == "example" and manifest.get("is_example") is not True:
        warnings.append("status=example but is_example is not true")

    errors += validate_status_dimensions(manifest.get("status_dimensions"),
                                         "manifest")
    errors += validate_originality_cost_outcome(manifest)
    reg = registries if registries is not None else load_registries()
    pack_ids = {p.get("id") for p in reg.get("format_packs", {}).get("format_packs", [])}
    if pack_ids and manifest.get("format_pack") not in pack_ids:
        errors.append(f"unknown format_pack: {manifest.get('format_pack')!r} "
                      f"(known: {sorted(pack_ids)})")
    cap_ids = {c.get("id") for c in list_capabilities(reg)}

    scenes = manifest.get("scenes")
    if scenes is not None and not isinstance(scenes, list):
        errors.append("scenes must be a list")
        scenes = []
    seen = set()
    for i, scene in enumerate(scenes or []):
        where = f"scenes[{i}]"
        if not isinstance(scene, dict):
            errors.append(f"{where} must be an object")
            continue
        for field in ("id", "purpose", "capability"):
            if not scene.get(field):
                errors.append(f"{where} missing required field: {field}")
        if scene.get("id") in seen:
            errors.append(f"{where} duplicate scene id: {scene.get('id')!r}")
        seen.add(scene.get("id"))
        if cap_ids and scene.get("capability") and scene["capability"] not in cap_ids:
            errors.append(f"{where} unknown capability: {scene['capability']!r}")
        errors += validate_status_dimensions(
            scene.get("status_dimensions"), where)
        if manifest.get("status") in ("publishable", "published"):
            cap = get_capability(scene.get("capability") or "", reg) or {}
            prod = ((cap.get("status_dimensions") or {})
                    .get("production_readiness") or {}).get("level")
            if prod in ("blocked", "fail", "not-ready"):
                errors.append(
                    f"{where} capability {scene.get('capability')!r} "
                    f"production_readiness={prod} but manifest claims "
                    f"{manifest.get('status')}")
        rights = (scene.get("rights") or {}).get("status")
        if rights is not None and rights not in RIGHTS_STATUSES:
            errors.append(f"{where} unknown rights.status: {rights!r}")
        if rights in ("unverified", "blocked") and manifest.get("status") in (
                "publishable", "published"):
            errors.append(f"{where} rights {rights} but manifest claims "
                          f"{manifest.get('status')}")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "id": manifest.get("id"), "scenes": len(scenes or [])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    p_caps = sub.add_parser("capabilities"); p_caps.add_argument("--json", action="store_true")
    p_cap = sub.add_parser("capability"); p_cap.add_argument("id")
    p_val = sub.add_parser("validate-manifest"); p_val.add_argument("path")
    p_sel = sub.add_parser("select"); p_sel.add_argument("tags", nargs="+")
    sub.add_parser("benchmarks")
    args = ap.parse_args(argv)

    if args.cmd == "verify":
        report = verify_paths()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    if args.cmd == "capabilities":
        caps = list_capabilities()
        if args.json:
            print(json.dumps(caps, ensure_ascii=False, indent=2))
        else:
            for c in caps:
                dims = c.get("status_dimensions") or {}
                eng = (dims.get("engineering_capability") or {}).get("level", "-")
                prod = (dims.get("production_readiness") or {}).get("level", "-")
                print(f"{c.get('id'):<38} {c.get('kind',''):<8} {c.get('status',''):<14} "
                      f"eng={eng:<14} prod={prod:<12} {c.get('name','')}")
        return 0
    if args.cmd == "capability":
        cap = get_capability(args.id)
        if cap is None:
            print(f"unknown capability: {args.id}", file=sys.stderr)
            print("known: " + ", ".join(c.get("id", "?") for c in list_capabilities()),
                  file=sys.stderr)
            return 2
        print(json.dumps(cap, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "validate-manifest":
        result = validate_manifest(args.path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    if args.cmd == "select":
        result = select_method(args.tags)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    if args.cmd == "benchmarks":
        print(json.dumps(load_benchmarks(), ensure_ascii=False, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
