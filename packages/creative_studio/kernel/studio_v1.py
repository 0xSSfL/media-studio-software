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
from datetime import date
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
        if dim.get("level") and not (isinstance(dim["level"], str)
                                     and dim["level"] in DIMENSION_LEVELS):
            errors.append(f"{where} unknown level: {dim['level']!r}")
        for i, exc in enumerate(dim.get("exceptions") or []):
            ewhere = f"{where}.exceptions[{i}]"
            if not isinstance(exc, dict):
                errors.append(f"{ewhere} must be an object")
                continue
            for field in ("level", "scope", "evidence"):
                if not exc.get(field):
                    errors.append(f"{ewhere} missing required field: {field}")
            if exc.get("level") and not (isinstance(exc["level"], str)
                                         and exc["level"] in DIMENSION_LEVELS):
                errors.append(f"{ewhere} unknown level: {exc['level']!r}")
    return errors



SOURCE_KINDS = {"original", "licensed", "authorized", "campaign",
                "public-domain", "unknown"}
OUTCOME_DECISIONS = {"pending", "scale", "iterate", "park", "reject"}


def _finite_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # huge int literal
        return False


def _nonneg_number(value) -> bool:
    return _finite_number(value) and value >= 0


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_date(value) -> bool:
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _nonneg_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) \
        and value >= 0


def _validate_money(value, where: str, signed: bool = False) -> list[str]:
    if not isinstance(value, dict):
        return [f"{where} must be an object with amount+currency"]
    errors = []
    amount = value.get("amount")
    ok = _finite_number(amount) and (signed or amount >= 0)
    if not ok:
        errors.append(f"{where}.amount must be a "
                      f"{'finite number' if signed else 'number >= 0'}")
    cur = value.get("currency")
    if not (isinstance(cur, str) and re.fullmatch(r"[A-Z]{3}", cur)):
        errors.append(f"{where}.currency must be a 3-letter code")
    return errors


# Kinds whose use rests on someone else's permission: a commercial
# (publishable) manifest must point at the authorization record.
AUTHORIZATION_KINDS = {"licensed", "authorized", "campaign"}
REVENUE_STREAMS = {"owned-channel", "paid-clipping-campaign", "other"}


def validate_originality_cost_outcome(manifest: dict) -> list[str]:
    """Optional lightweight originality/provenance + cost/outcome blocks.

    Owner-approved 2026-12-24, inside the existing production manifest
    (no separate subsystem).

    Commercial gate: status=publishable means ready for commercial
    publishing, so originality/provenance/authorization records must be
    COMPLETE there -- originality block present, evidence pack ref,
    script and/or edit-decision ref, disclosure statement, and every
    source with provenance ref, transformation, cleared (or
    not-applicable) rights, plus an authorization ref for
    licensed/authorized/campaign sources. Historical manifests
    (status=published and every internal status: example/planned/
    in-production/qa/owner-gate/parked) stay backward-compatible:
    absent blocks are OK, but declared unknown/unverified/blocked
    sources still fail publishable/published claims. To commercially
    re-publish a historical item, bring it back through publishable.

    Economics (owned channels and paid clipping campaigns alike):
    revenue_estimated, earnings_approved_unpaid, payments_received
    (legacy alias revenue_withdrawn), production_expenses and
    net_profit are distinct. Only payments_received is money in hand;
    net_profit must equal payments_received - production_expenses in
    one currency -- estimated/approved amounts never count as profit.
    """
    errors = []
    status = manifest.get("status")
    commercial_gate = status == "publishable"
    declared_check = status in ("publishable", "published")

    orig = manifest.get("originality")
    if "originality" in manifest and orig is None:
        errors.append("originality must be an object")
    if commercial_gate and not isinstance(orig, dict):
        errors.append("originality records must be complete before "
                      "commercial publishing: status=publishable "
                      "requires an originality block")
    if orig is not None:
        if not isinstance(orig, dict):
            errors.append("originality must be an object")
        else:
            if commercial_gate:
                if not _nonempty_str(orig.get("evidence_pack_ref")):
                    errors.append("originality.evidence_pack_ref required "
                                  "before commercial publishing")
                if not (_nonempty_str(orig.get("script_ref")) or
                        _nonempty_str(orig.get("edit_decisions_ref"))):
                    errors.append("originality script_ref and/or "
                                  "edit_decisions_ref required before "
                                  "commercial publishing")
                if not _nonempty_str(orig.get("disclosure")):
                    errors.append("originality.disclosure required before "
                                  "commercial publishing (state the "
                                  "disclosure, or that none applies)")
            sources = orig.get("sources", [])
            if not isinstance(sources, list):
                errors.append("originality.sources must be a list")
                sources = []
            if commercial_gate and not sources:
                errors.append("originality.sources must list every source "
                              "before commercial publishing")
            for i, src in enumerate(sources):
                where = f"originality.sources[{i}]"
                if not isinstance(src, dict):
                    errors.append(f"{where} must be an object")
                    continue
                if not _nonempty_str(src.get("id")):
                    errors.append(f"{where} missing required field: id")
                for field in ("kind", "rights_status"):
                    if not src.get(field):
                        errors.append(f"{where} missing required field: {field}")
                if src.get("kind") and not (isinstance(src["kind"], str)
                                            and src["kind"] in SOURCE_KINDS):
                    errors.append(f"{where} unknown kind: {src['kind']!r}")
                if src.get("rights_status") and not (
                        isinstance(src["rights_status"], str)
                        and src["rights_status"] in RIGHTS_STATUSES):
                    errors.append(f"{where} unknown rights_status: "
                                  f"{src['rights_status']!r}")
                if declared_check and (src.get("kind") == "unknown" or
                                       src.get("rights_status") in
                                       ("unverified", "blocked")):
                    errors.append(
                        f"{where} kind/rights not cleared but manifest "
                        f"claims {status}")
                if "credits" in src and not (
                        isinstance(src["credits"], list) and all(
                            isinstance(c, str) for c in src["credits"])):
                    errors.append(f"{where}.credits must be a list of "
                                  f"strings")
                if commercial_gate:
                    if not _nonempty_str(src.get("ref")):
                        errors.append(f"{where} missing provenance ref "
                                      f"before commercial publishing")
                    if not _nonempty_str(src.get("transformation")):
                        errors.append(f"{where} missing transformation "
                                      f"(genuine editorial contribution) "
                                      f"before commercial publishing")
                    if src.get("rights_status") not in \
                            ("cleared", "not-applicable"):
                        errors.append(
                            f"{where} rights_status="
                            f"{src.get('rights_status')!r} is not complete "
                            f"for commercial publishing (need cleared or "
                            f"not-applicable)")
                    if isinstance(src.get("kind"), str) and \
                            src["kind"] in AUTHORIZATION_KINDS and \
                            not _nonempty_str(src.get("authorization_ref")):
                        errors.append(
                            f"{where} kind={src.get('kind')!r} requires "
                            f"authorization_ref before commercial "
                            f"publishing")

    cash_items = []
    cost = manifest.get("production_cost")
    if "production_cost" in manifest and cost is None:
        errors.append("production_cost must be an object")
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
            cash = cost.get("cash", [])
            if isinstance(cash, list):
                cash_items = [c for c in cash if isinstance(c, dict)]
            if not isinstance(cash, list):
                errors.append("production_cost.cash must be a list")
            else:
                for i, item in enumerate(cash):
                    where = f"production_cost.cash[{i}]"
                    errors += _validate_money(item, where)
                    if isinstance(item, dict) and not item.get("what"):
                        errors.append(f"{where} missing required field: what")

    outcome = manifest.get("outcome")
    if "outcome" in manifest and outcome is None:
        errors.append("outcome must be an object")
    if outcome is not None:
        if not isinstance(outcome, dict):
            errors.append("outcome must be an object")
        else:
            for field in ("views_public", "views_engaged"):
                if field in outcome and not _nonneg_int(outcome[field]):
                    errors.append(f"outcome.{field} must be an integer >= 0")
            if "measured_at" in outcome and \
                    not _valid_date(outcome["measured_at"]):
                errors.append("outcome.measured_at must be a YYYY-MM-DD "
                              "date")
            for field in ("revenue_estimated", "earnings_approved_unpaid",
                          "payments_received", "revenue_withdrawn",
                          "production_expenses"):
                if field in outcome:
                    errors += _validate_money(outcome[field],
                                              f"outcome.{field}")
            if "net_profit" in outcome:
                errors += _validate_money(outcome["net_profit"],
                                          "outcome.net_profit", signed=True)
            if "revenue_stream" in outcome and not (
                    isinstance(outcome["revenue_stream"], str)
                    and outcome["revenue_stream"] in REVENUE_STREAMS):
                errors.append(f"outcome unknown revenue_stream: "
                              f"{outcome['revenue_stream']!r}")
            if "decision" in outcome and not (
                    isinstance(outcome["decision"], str)
                    and outcome["decision"] in OUTCOME_DECISIONS):
                errors.append(f"outcome unknown decision: "
                              f"{outcome['decision']!r}")
            for field in ("earnings_approved_unpaid", "payments_received",
                          "revenue_withdrawn"):
                if field in outcome and \
                        not _valid_date(outcome.get("measured_at")):
                    errors.append(f"outcome.{field} requires measured_at "
                                  f"(approved/received money is dated)")
            # payments_received is the current name; revenue_withdrawn is
            # its legacy alias. Both present must agree -- never summed.
            received = outcome.get("payments_received")
            legacy = outcome.get("revenue_withdrawn")
            if isinstance(received, dict) and isinstance(legacy, dict) and \
                    (received.get("amount") != legacy.get("amount") or
                     received.get("currency") != legacy.get("currency")):
                errors.append("outcome.payments_received and legacy "
                              "revenue_withdrawn disagree (same money, "
                              "record it once)")
            if received is None:
                received = legacy
            expenses = outcome.get("production_expenses")
            # Itemised cash is part of expenses: the total may exceed it
            # (fees, tax, unitemised), never fall below it same-currency.
            if isinstance(expenses, dict) and \
                    _nonneg_number(expenses.get("amount")):
                itemised = sum(c["amount"] for c in cash_items
                               if c.get("currency") ==
                               expenses.get("currency")
                               and _nonneg_number(c.get("amount")))
                if itemised > expenses["amount"] + 0.005:
                    errors.append("outcome.production_expenses is below "
                                  "itemised production_cost.cash in the "
                                  "same currency")
                foreign = [c for c in cash_items
                           if c.get("currency") != expenses.get("currency")
                           and _nonneg_number(c.get("amount"))
                           and c["amount"] > 0]
                if foreign:
                    errors.append("production_cost.cash in another "
                                  "currency than production_expenses: "
                                  "convert explicitly into "
                                  "production_expenses (no implied FX)")
            if "net_profit" in outcome:
                net = outcome["net_profit"]
                if not isinstance(received, dict) or \
                        not isinstance(expenses, dict):
                    errors.append("outcome.net_profit requires "
                                  "payments_received and "
                                  "production_expenses (estimated or "
                                  "approved-unpaid earnings are not "
                                  "profit)")
                elif isinstance(net, dict) and \
                        _nonneg_number(received.get("amount")) and \
                        _nonneg_number(expenses.get("amount")) and \
                        _finite_number(net.get("amount")):
                    currencies = {c for c in (received.get("currency"),
                                              expenses.get("currency"),
                                              net.get("currency"))
                                  if isinstance(c, str)}
                    if len(currencies) != 1 or not all(
                            isinstance(x.get("currency"), str)
                            for x in (received, expenses, net)):
                        errors.append("outcome.net_profit, "
                                      "payments_received and "
                                      "production_expenses must share "
                                      "one currency (convert explicitly, "
                                      "no implied FX)")
                    elif abs(net["amount"] - (received["amount"] -
                                              expenses["amount"])) > 0.01:
                        errors.append("outcome.net_profit must equal "
                                      "payments_received - "
                                      "production_expenses")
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



def _publishable_dimension_errors(dimensions, where: str) -> list[str]:
    """A declared scene or manifest dimension must not contradict release readiness.

    Old manifests may omit dimensions. This is a declaration check, not a
    substitute for verifying an asset's rights, reviewing evidence, or obtaining
    explicit owner publication approval.
    """
    if not isinstance(dimensions, dict):
        return []  # structural errors are reported by validate_status_dimensions
    errors = []
    for dim in ("rights_readiness", "production_readiness"):
        record = dimensions.get(dim)
        if not isinstance(record, dict):
            continue
        level = record.get("level")
        blocked = (level not in ("cleared", "not-applicable")
                   if dim == "rights_readiness"
                   else level in ("blocked", "fail", "not-ready"))
        if blocked:
            errors.append(f"{where}.{dim}={level} but manifest claims publishable")
    return errors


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
    if "status" in manifest and manifest.get("status") not in (
            "example", "planned", "in-production", "qa", "owner-gate",
            "publishable", "published", "parked"):
        errors.append(f"unknown status: {manifest.get('status')!r}")
    if manifest.get("status") == "example" and manifest.get("is_example") is not True:
        warnings.append("status=example but is_example is not true")

    errors += validate_status_dimensions(manifest.get("status_dimensions"),
                                         "manifest")
    errors += validate_originality_cost_outcome(manifest)
    reg = registries if registries is not None else load_registries()
    pack_ids = {p.get("id") for p in reg.get("format_packs", {}).get("format_packs", [])}
    if pack_ids and not (isinstance(manifest.get("format_pack"), str)
                         and manifest["format_pack"] in pack_ids):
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
        if cap_ids and scene.get("capability") and not (
                isinstance(scene["capability"], str)
                and scene["capability"] in cap_ids):
            errors.append(f"{where} unknown capability: {scene['capability']!r}")
        errors += validate_status_dimensions(
            scene.get("status_dimensions"), where)
        if manifest.get("status") in ("publishable", "published"):
            cap_id = scene.get("capability")
            cap = get_capability(cap_id if isinstance(cap_id, str)
                                 else "", reg) or {}
            prod = ((cap.get("status_dimensions") or {})
                    .get("production_readiness") or {}).get("level")
            if prod in ("blocked", "fail", "not-ready"):
                errors.append(
                    f"{where} capability {scene.get('capability')!r} "
                    f"production_readiness={prod} but manifest claims "
                    f"{manifest.get('status')}")
        rights_record = scene.get("rights")
        rights = rights_record.get("status") if isinstance(rights_record, dict) else None
        if "rights" in scene:
            if not isinstance(rights_record, dict):
                errors.append(f"{where}.rights must be an object")
            elif not (isinstance(rights, str) and rights in RIGHTS_STATUSES):
                errors.append(f"{where} unknown rights.status: {rights!r}")
        if manifest.get("status") == "publishable":
            # Explicit conditional or absent status in a declared rights
            # record is not clearance; absence of the whole optional record
            # retains backward compatibility with complete originality data.
            if "rights" in scene and rights not in ("cleared", "not-applicable"):
                errors.append(f"{where} rights {rights} but manifest claims publishable")
            errors += _publishable_dimension_errors(
                scene.get("status_dimensions"), f"{where}.status_dimensions")
        elif manifest.get("status") == "published" and rights in ("unverified", "blocked"):
            errors.append(f"{where} rights {rights} but manifest claims published")
    rights_summary = manifest.get("rights_summary")
    summary_status = rights_summary.get("status") if isinstance(rights_summary, dict) else None
    if "rights_summary" in manifest:
        if not isinstance(rights_summary, dict):
            errors.append("rights_summary must be an object")
        elif not (isinstance(summary_status, str) and summary_status in RIGHTS_STATUSES):
            errors.append(f"unknown rights_summary.status: {summary_status!r}")
    if manifest.get("status") == "publishable":
        # Commercial gate: the manifest's own declarations must not
        # contradict readiness (worst declared status governs).
        if manifest.get("is_example") is True:
            errors.append("is_example=true but manifest claims publishable")
        if not scenes:
            errors.append("publishable manifest has no scenes")
        if "rights_summary" in manifest and summary_status not in ("cleared", "not-applicable"):
            errors.append(f"rights_summary.status={summary_status} but manifest claims publishable")
        errors += _publishable_dimension_errors(
            manifest.get("status_dimensions"), "status_dimensions")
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
