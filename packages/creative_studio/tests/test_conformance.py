"""Conformance: shipped engine capability records + benchmark registry.

Adapted from architecture/v1/tests/test_conformance.py; paths inside the
records are sanitised ${..._ROOT} placeholders (external material), the
record shapes are unchanged.
"""
import glob
import json
import os
import unittest

BASE = os.path.join(os.path.dirname(__file__), "..")


class Conformance(unittest.TestCase):
    def test_engine_capabilities_conform(self):
        files = glob.glob(os.path.join(BASE, "engines/*/capability.json"))
        self.assertEqual(len(files), 10)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            for key in ("id", "name", "kind", "status",
                        "implementation_paths", "interface", "caps",
                        "rights", "qa", "failure_modes"):
                self.assertIn(key, d, f)
            self.assertIn(d["status"],
                          ("operational", "consolidation", "blocked",
                           "proposal"), f)
            self.assertIsInstance(d["caps"], list, f)
            self.assertIn("inputs", d["interface"], f)
            self.assertIn("outputs", d["interface"], f)

    def test_benchmark_records_conform(self):
        with open(os.path.join(BASE, "benchmarks/benchmarks.json"),
                  encoding="utf-8") as fh:
            b = json.load(fh)
        self.assertEqual(len(b["benchmarks"]), 9)
        for x in b["benchmarks"]:
            for key in ("id", "capability", "title", "status",
                        "evidence_paths", "limits", "qa"):
                self.assertIn(key, x, x.get("id"))
            self.assertIn(x["status"],
                          ("pass", "fail", "blocked", "proposal"), x["id"])


if __name__ == "__main__":
    unittest.main()
