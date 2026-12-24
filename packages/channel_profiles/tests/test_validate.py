import copy, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate import validate

EX = Path(__file__).resolve().parents[1] / "examples"


def load(name):
    return json.loads((EX / name).read_text())


class TestChannelProfiles(unittest.TestCase):
    def test_youssef_example_valid(self):
        self.assertEqual(validate(load("youssef-kay3awed.json")), [])

    def test_sample_clipping_example_valid(self):
        self.assertEqual(validate(load("sample-clipping-channel.json")), [])

    def test_schema_file_matches_version(self):
        schema = json.loads((EX.parent / "channel-profile.schema.json").read_text())
        self.assertEqual(schema["$id"], "channel-profile/1")
        self.assertEqual(schema["properties"]["schema_version"]["const"],
                         "channel-profile/1")

    def test_missing_required_rejected(self):
        p = load("youssef-kay3awed.json"); del p["audience"]
        self.assertTrue(any("audience" in e for e in validate(p)))

    def test_bad_channel_id_rejected(self):
        p = load("youssef-kay3awed.json"); p["channel_id"] = "Youssef Kay3awed!"
        self.assertTrue(any("channel_id" in e for e in validate(p)))

    def test_unknown_field_rejected(self):
        p = load("youssef-kay3awed.json"); p["api_key"] = "nope"
        self.assertTrue(any("unknown field" in e for e in validate(p)))

    def test_clipping_without_authorization_rejected(self):
        p = load("sample-clipping-channel.json")
        p["source_policy"]["authorization_required"] = False
        self.assertTrue(any("authorization" in e for e in validate(p)))

    def test_sample_must_be_labelled(self):
        p = load("sample-clipping-channel.json"); p["display_name"] = "Real Brand"
        self.assertTrue(any("SAMPLE" in e for e in validate(p)))

    def test_wrong_schema_version_rejected(self):
        p = copy.deepcopy(load("youssef-kay3awed.json"))
        p["schema_version"] = "channel-profile/99"
        self.assertTrue(any("schema_version" in e for e in validate(p)))

    def test_duration_range_checked(self):
        p = load("sample-clipping-channel.json")
        p["production"]["typical_duration_s"] = {"min": 600, "max": 15}
        self.assertTrue(any("typical_duration_s" in e for e in validate(p)))


if __name__ == "__main__":
    unittest.main()


class TestValidatorHardening(unittest.TestCase):
    def test_nested_unknown_fields_rejected(self):
        for mutate in (
            lambda p: p.update(branding={"api_key": "x"}),
            lambda p: p["publishing"]["feedback"].update(api_key="x"),
            lambda p: p["platforms"][0].update(api_key="x"),
        ):
            p = load("youssef-kay3awed.json"); mutate(p)
            self.assertTrue(validate(p), mutate)

    def test_malformed_types_rejected_not_crash(self):
        for mutate in (
            lambda p: p.update(kind=["original"]),
            lambda p: p["source_policy"].update(allowed_sources=[["original"]]),
            lambda p: p.update(platforms=123),
            lambda p: p.update(display_name=123),
            lambda p: p["publishing"].update(approval_required="yes"),
            lambda p: p["production"].update(
                typical_duration_s={"min": -5, "max": "x"}),
        ):
            p = load("youssef-kay3awed.json"); mutate(p)
            self.assertTrue(validate(p), mutate)

    def test_licensed_source_requires_authorization(self):
        p = load("sample-clipping-channel.json")
        p["source_policy"]["allowed_sources"] = ["licensed"]
        p["source_policy"]["authorization_required"] = False
        self.assertTrue(any("authorization" in e for e in validate(p)))
