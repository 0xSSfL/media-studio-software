"""Tests for creative_studio kernel + example registries + contracts.

Stdlib only; must pass in a fresh copy with no external studio tree:
external registry paths are ${..._ROOT} placeholders with exists=null
(unverified), shipped paths are package-relative with exists=true.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

V1 = Path(__file__).resolve().parent.parent  # package root
sys.path.insert(0, str(V1 / "kernel"))
import studio_v1 as k  # noqa: E402


class TestRegistries(unittest.TestCase):
    def test_nine_engines_plus_services(self):
        caps = k.list_capabilities()
        engines = [c for c in caps if c["kind"] == "engine"]
        services = {c["id"] for c in caps if c["kind"] == "service"}
        self.assertEqual(len(engines), 9)
        self.assertTrue({"studio-kernel", "independent-qa",
                         "knowledge-plane", "publishing-analytics"} <= services)

    def test_statuses_valid(self):
        for c in k.list_capabilities():
            self.assertIn(c["status"], k.STATUSES, c["id"])
            for field in ("implementation_paths", "interface", "caps",
                          "rights", "qa", "failure_modes"):
                self.assertIn(field, c, f"{c['id']}.{field}")

    def test_verify_no_drift(self):
        report = k.verify_paths()
        self.assertGreater(report["checked"], 50)
        self.assertEqual(report["drift"], [], report["drift"])
        self.assertTrue(report["ok"])
        # Shipped paths verified on disk; external ones unverified, not drift.
        shipped = [c for c in report["unverified_external"]]
        self.assertTrue(all(c["declared_exists"] is None for c in shipped))
        self.assertGreater(len(shipped), 50)

    def test_drift_detection_preserved(self):
        # Synthetic live registry: declared-vs-actual mismatch is drift
        # in both directions; honestly-labelled missing is not.
        with tempfile.TemporaryDirectory() as td:
            present = Path(td) / "present.txt"; present.write_text("x")
            reg = {"capabilities": {"capabilities": [{
                "id": "x", "status": "operational",
                "implementation_paths": [
                    {"path": str(Path(td) / "absent.txt"), "exists": True},
                    {"path": str(present), "exists": False},
                    {"path": str(Path(td) / "gone.txt"), "exists": False},
                    {"path": "${STUDIO_ROOT}/whatever", "exists": None},
                    {"path": "kernel/studio_v1.py", "exists": True}]}]},
                "assets": {"assets": []}, "format_packs": {"format_packs": []}}
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("STUDIO_ROOT", None)
                report = k.verify_paths(reg)
            self.assertFalse(report["ok"])
            self.assertEqual(len(report["drift"]), 2, report["drift"])
            self.assertEqual(len(report["labelled_missing"]), 1)
            self.assertEqual(len(report["unverified_external"]), 1)

    def test_placeholder_roots_from_env_and_config(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"STUDIO_ROOT": td}):
                self.assertEqual(k.resolve_path("${STUDIO_ROOT}/a/b"),
                                 Path(td) / "a" / "b")
            cfg = Path(td) / "config.json"
            cfg.write_text(json.dumps({"roots": {"studio_root": td}}))
            env = {"CREATIVE_STUDIO_CONFIG": str(cfg)}
            with mock.patch.dict(os.environ, env, clear=False):
                os.environ.pop("STUDIO_ROOT", None)
                self.assertEqual(k.resolve_path("${STUDIO_ROOT}/a"),
                                 Path(td) / "a")
            # Package-relative paths resolve inside the package.
            self.assertTrue(k.resolve_path("kernel/studio_v1.py").is_file())

    def test_capability_lookup(self):
        self.assertEqual(k.get_capability("geography")["status"], "operational")
        self.assertIsNone(k.get_capability("no-such-capability"))

    def test_assets_have_provenance_rights_tier(self):
        assets = k.load_registries()["assets"]["assets"]
        self.assertGreaterEqual(len(assets), 10)
        for a in assets:
            self.assertTrue(a["provenance"] and a["quality_tier"], a["id"])
            self.assertIn(a["rights"]["status"], k.RIGHTS_STATUSES, a["id"])

    def test_format_packs_separate(self):
        packs = {p["id"] for p in
                 k.load_registries()["format_packs"]["format_packs"]}
        self.assertTrue({"documentary", "youssef"} <= packs)


class TestContracts(unittest.TestCase):
    def test_schemas_valid_json_draft2020(self):
        schemas = sorted((V1 / "contracts").glob("*.schema.json"))
        self.assertEqual(len(schemas), 5)
        for s in schemas:
            d = json.loads(s.read_text(encoding="utf-8"))
            self.assertEqual(d["$schema"],
                             "https://json-schema.org/draft/2020-12/schema", s.name)
            self.assertTrue(d["required"], s.name)

    def test_examples_validate_and_are_examples(self):
        examples = sorted((V1 / "contracts" / "examples").glob("*manifest*.json"))
        self.assertEqual(len(examples), 2)
        for e in examples:
            data = json.loads(e.read_text(encoding="utf-8"))
            self.assertTrue(data["is_example"], e.name)
            self.assertEqual(data["status"], "example", e.name)
            result = k.validate_manifest(e)
            self.assertTrue(result["ok"], (e.name, result))

    def test_scene_contract_examples(self):
        scenes = sorted((V1 / "contracts" / "examples").glob("*scene-contract*.json"))
        self.assertEqual(len(scenes), 2)
        cap_ids = {c["id"] for c in k.list_capabilities()}
        for s in scenes:
            d = json.loads(s.read_text(encoding="utf-8"))
            self.assertTrue(d["is_example"], s.name)
            self.assertIn(d["capability"], cap_ids, s.name)


class TestValidation(unittest.TestCase):
    def test_rejects_missing_fields_and_unknown_refs(self):
        bad = {"schema_version": "1.0", "id": "X", "title": "x",
               "format_pack": "nope", "status": "planned",
               "scenes": [{"id": "S1", "purpose": "p", "capability": "nope"}]}
        result = k.validate_manifest(bad)
        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 2)

    def test_publishable_with_unverified_rights_rejected(self):
        bad = {"schema_version": "1.0", "id": "X", "title": "x",
               "format_pack": "documentary", "status": "publishable",
               "scenes": [{"id": "S1", "purpose": "p", "capability": "geography",
                           "rights": {"status": "unverified"}}]}
        self.assertFalse(k.validate_manifest(bad)["ok"])


    def _manifest(self, **extra):
        m = {"schema_version": "1.0", "id": "X", "title": "x",
             "format_pack": "documentary", "status": "planned",
             "scenes": [{"id": "S1", "purpose": "p",
                         "capability": "geography",
                         "rights": {"status": "cleared"}}]}
        m.update(extra)
        return m

    def test_originality_cost_outcome_valid(self):
        m = self._manifest(
            originality={"evidence_pack_ref": "refs/pack/",
                         "sources": [{"id": "SRC-1", "kind": "authorized",
                                      "rights_status": "cleared",
                                      "authorization_ref": "refs/auth.pdf",
                                      "transformation": "original commentary"}]},
            production_cost={"owner_minutes": 30, "agent_minutes": 120,
                             "agent_tokens": 50000, "cpu_minutes": 12,
                             "cash": [{"amount": 0, "currency": "USD",
                                       "what": "none"}]},
            outcome={"measured_at": "2026-12-24", "views_public": 1000,
                     "revenue_estimated": {"amount": 2.5, "currency": "USD"},
                     "revenue_withdrawn": {"amount": 0, "currency": "USD"},
                     "decision": "iterate"})
        self.assertTrue(k.validate_manifest(m)["ok"],
                        k.validate_manifest(m)["errors"])

    def test_originality_unknown_source_blocks_publishable(self):
        m = self._manifest(status="publishable",
                           originality={"sources": [
                               {"id": "S", "kind": "unknown",
                                "rights_status": "unverified"}]})
        self.assertFalse(k.validate_manifest(m)["ok"])

    def test_cost_outcome_reject_bad_values(self):
        m = self._manifest(
            production_cost={"owner_minutes": -5,
                             "cash": [{"amount": 1, "currency": "US"}]},
            outcome={"views_public": -1, "decision": "moon",
                     "revenue_withdrawn": {"amount": 10,
                                           "currency": "USD"}})
        result = k.validate_manifest(m)
        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 4)

    def test_schema_carries_originality_cost_outcome(self):
        schema = json.loads((V1 / "contracts" /
                             "production-manifest.schema.json")
                            .read_text(encoding="utf-8"))
        for block in ("originality", "production_cost", "outcome"):
            self.assertIn(block, schema["properties"])

    def test_missing_file_graceful(self):
        self.assertFalse(k.validate_manifest("/nonexistent/x.json")["ok"])


class TestAdapters(unittest.TestCase):
    def test_selector_adapter(self):
        # External selector is not shipped; prove the adapter contract
        # against a synthetic selector with the same CLI shape.
        with tempfile.TemporaryDirectory() as td:
            sel = Path(td) / "select_method.py"
            sel.write_text("import json,sys; print(json.dumps("
                           "{'scene_type':'geography_map_terrain',"
                           "'tags':sys.argv[2:]}))")
            result = k.select_method(["geography", "map", "terrain"],
                                     selector=sel)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["scene_type"],
                         "geography_map_terrain")

    def test_selector_unconfigured_graceful(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            for var in ("STUDIO_SELECTOR", "STUDIO_ROOT",
                        "CREATIVE_STUDIO_CONFIG"):
                os.environ.pop(var, None)
            result = k.select_method(["geography"])
        self.assertFalse(result["ok"])
        self.assertIn("STUDIO_SELECTOR", result["error"])

    def test_benchmarks_graceful(self):
        result = k.load_benchmarks()
        self.assertIn("present", result)
        self.assertIsInstance(result["benchmarks"], list)



class TestDimensionalStatus(unittest.TestCase):
    """Owner correction 2026-12-23: a failed hero/asset/sub-route scopes
    to a dimension, never to whole-engine BLOCKED."""

    def test_all_registry_entries_have_six_dimensions(self):
        reg = k.load_registries()
        entries = list(k.list_capabilities(reg))
        entries += reg["assets"]["assets"]
        entries += reg["format_packs"]["format_packs"]
        self.assertGreaterEqual(len(entries), 13 + 15 + 3)
        for e in entries:
            dims = e["status_dimensions"]
            self.assertEqual(set(dims), set(k.DIMENSION_NAMES), e["id"])
            for name, dim in dims.items():
                self.assertIn(dim["level"], k.DIMENSION_LEVELS,
                              f"{e['id']}.{name}")
                self.assertTrue(dim["scope"] and dim["evidence"],
                                f"{e['id']}.{name}")
        self.assertEqual(k.validate_registry_status(reg), [])

    def test_character_engine_not_blocked_by_ep004_hero(self):
        cap = k.get_capability("character-3d-animation")
        self.assertNotEqual(cap["status"], "blocked")
        dims = cap["status_dimensions"]
        self.assertEqual(dims["engineering_capability"]["level"], "preview")
        self.assertEqual(dims["preview_validation"]["level"], "preview")
        self.assertEqual(dims["asset_quality"]["level"], "conditional")
        hero = [x for x in dims["asset_quality"]["exceptions"]
                if "EP004" in x["scope"]]
        self.assertEqual(len(hero), 1)
        self.assertEqual(hero[0]["level"], "fail")
        self.assertEqual(dims["production_readiness"]["level"], "not-ready")
        render_exc = dims["rendering_capacity"]["exceptions"]
        self.assertTrue(any(x["level"] == "blocked" and "1080p" in x["scope"]
                            for x in render_exc))
        # Taziri/Bob/Yusuf evidence is registered and on disk.
        roles = " ".join(p.get("role", "") for p in cap["implementation_paths"])
        for name in ("Taziri", "Bob", "Yusuf"):
            self.assertIn(name, roles)

    def test_scoped_blocks_elsewhere(self):
        ai = k.get_capability("ai-imagery-video-hybrid")
        self.assertNotEqual(ai["status"], "blocked")
        self.assertTrue(any(
            x["level"] == "blocked" and "native AI video" in x["scope"]
            for x in ai["status_dimensions"]["engineering_capability"]
            ["exceptions"]))
        pub = k.get_capability("publishing-analytics")
        self.assertNotEqual(pub["status"], "blocked")
        self.assertEqual(
            pub["status_dimensions"]["production_readiness"]["level"],
            "blocked")
        packs = {p["id"]: p for p in
                 k.load_registries()["format_packs"]["format_packs"]}
        self.assertNotEqual(packs["youssef"]["status"], "blocked")
        self.assertEqual(
            packs["youssef"]["status_dimensions"]
            ["production_readiness"]["level"], "not-ready")

    def test_whole_blocked_contradiction_rejected(self):
        reg = {"capabilities": {"capabilities": [{
            "id": "x", "status": "blocked",
            "status_dimensions": {"engineering_capability": {
                "level": "preview", "scope": "s", "evidence": "e"}}}]},
            "assets": {"assets": []}, "format_packs": {"format_packs": []}}
        errors = k.validate_registry_status(reg)
        self.assertTrue(any("whole-entry status=blocked" in e
                            for e in errors), errors)

    def test_manifest_dimensional_claims_validated(self):
        bad = {"schema_version": "1.0", "id": "X", "title": "x",
               "format_pack": "youssef", "status": "planned",
               "status_dimensions": {"bogus": {"level": "preview",
                                               "scope": "s",
                                               "evidence": "e"}},
               "scenes": [{"id": "S1", "purpose": "p",
                           "capability": "character-3d-animation",
                           "status_dimensions": {
                               "asset_quality": {"level": "nope",
                                                 "scope": "s",
                                                 "evidence": "e"}}}]}
        result = k.validate_manifest(bad)
        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 2)

    def test_publishable_rejected_when_production_not_ready(self):
        bad = {"schema_version": "1.0", "id": "X", "title": "x",
               "format_pack": "youssef", "status": "publishable",
               "scenes": [{"id": "S1", "purpose": "p",
                           "capability": "character-3d-animation",
                           "rights": {"status": "cleared"}}]}
        result = k.validate_manifest(bad)
        self.assertFalse(result["ok"])
        self.assertTrue(any("production_readiness=not-ready" in e
                            for e in result["errors"]), result)

    def test_schemas_carry_status_dimensions(self):
        for s in sorted((V1 / "contracts").glob("*.schema.json")):
            d = json.loads(s.read_text(encoding="utf-8"))
            sd = d["properties"]["status_dimensions"]
            self.assertEqual(set(sd["properties"]),
                             set(k.DIMENSION_NAMES), s.name)
            # Backward compatible: never a required field.
            self.assertNotIn("status_dimensions", d["required"], s.name)


if __name__ == "__main__":
    unittest.main()
