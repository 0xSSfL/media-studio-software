import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from voice import (CUES_SCHEMA, CATALOGUE_SCHEMA, ElevenLabsProvider,
                   FishAudioProvider, SynthesisRequest, cues_from_timing,
                   get_provider, load_catalogue, placeholder_mouth_cues,
                   resolve_voice, validate_catalogue, validate_config,
                   validate_cues)

PKG = Path(__file__).resolve().parents[1]
LINE = "أنا شبعان. غير كليها نتي، على خاطرك."  # 36 chars, A1 audition line


def load_json(*parts):
    return json.loads(PKG.joinpath(*parts).read_text(encoding="utf-8"))


class TestElevenLabs(unittest.TestCase):
    def test_default_model_and_credit_estimate(self):
        est = ElevenLabsProvider().estimate(
            SynthesisRequest(text=LINE, voice_ref="voice-ref"))
        self.assertEqual(est.model, "eleven_v4")
        self.assertEqual(est.characters, 36)
        self.assertEqual(est.credits, 36.0)  # rate observed 2026-12-25 A1
        self.assertIsNone(est.commercial_use)  # verify, never assumed

    def test_prepare_is_credential_free(self):
        prepared = ElevenLabsProvider().prepare(SynthesisRequest(
            text=LINE, voice_ref="voice-ref", settings={"stability": 0.5}))
        self.assertTrue(prepared.url.endswith("/v1/text-to-speech/voice-ref"))
        self.assertEqual(prepared.credential_header, "xi-api-key")
        self.assertEqual(prepared.body["model_id"], "eleven_v4")
        self.assertEqual(prepared.body["voice_settings"], {"stability": 0.5})
        self.assertNotIn("credential", repr(prepared).lower()
                         .replace("credential_header", ""))

    def test_placeholder_voice_ref_rejected(self):
        with self.assertRaises(ValueError):
            SynthesisRequest(text=LINE, voice_ref="<VOICE_REF>")


class TestFishAudio(unittest.TestCase):
    def test_free_route_is_noncommercial(self):
        provider = FishAudioProvider()
        req = SynthesisRequest(text="صافي، لقيتها!", voice_ref="ref-1",
                               emotion="excited")
        est = provider.estimate(req)
        self.assertEqual(est.model, "fish-audio/s3-pro:free")
        self.assertEqual(est.amount_usd, 0.0)
        self.assertIs(est.commercial_use, False)
        prepared = provider.prepare(req)
        self.assertTrue(any("NON-COMMERCIAL" in w for w in prepared.warnings))
        self.assertEqual(prepared.body["input"], "[excited] صافي، لقيتها!")
        self.assertEqual(prepared.body["voice"], "ref-1")

    def test_existing_bracket_direction_not_doubled(self):
        prepared = FishAudioProvider().prepare(SynthesisRequest(
            text="[quiet, sincere] صافي.", voice_ref="ref-1",
            emotion="quiet"))
        self.assertTrue(prepared.body["input"].startswith("[quiet, sincere]"))

    def test_paid_route_estimate_by_utf8_bytes(self):
        # Arabic chars are 2 UTF-8 bytes; USD 15 per million bytes.
        text = "ا" * 1000
        est = FishAudioProvider().estimate(SynthesisRequest(
            text=text, voice_ref="ref-1", model="fish-audio/s3-pro"))
        self.assertEqual(est.utf8_bytes, 2000)
        self.assertAlmostEqual(est.amount_usd, 0.03)
        self.assertIsNone(est.commercial_use)


class TestSynthesizeTransport(unittest.TestCase):
    def test_fake_transport_receives_plan_and_credential(self):
        seen = {}

        def fake_transport(prepared, credential):
            seen["prepared"] = prepared
            seen["credential"] = credential
            return b"fake-audio"

        audio = get_provider("fish-audio").synthesize(
            SynthesisRequest(text="صافي.", voice_ref="ref-1"),
            fake_transport, "caller-supplied")
        self.assertEqual(audio, b"fake-audio")
        self.assertEqual(seen["credential"], "caller-supplied")
        self.assertNotIn("caller-supplied", repr(seen["prepared"]))

    def test_empty_credential_rejected(self):
        with self.assertRaises(ValueError):
            ElevenLabsProvider().synthesize(
                SynthesisRequest(text=LINE, voice_ref="v"),
                lambda p, c: b"", "")

    def test_invalid_spend_limit_rejected(self):
        for value in (float("nan"), float("inf"), True, -1):
            config=load_json("config.example.json")
            config["limits"]["max_usd_per_request"]=value
            self.assertTrue(any("max_usd_per_request" in e for e in validate_config(config)))

    def test_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            get_provider("nope")


class TestCatalogue(unittest.TestCase):
    def test_example_catalogue_valid(self):
        catalogue = load_catalogue(PKG / "examples" / "houma-cast.example.json")
        self.assertEqual(catalogue["schema_version"], CATALOGUE_SCHEMA)
        providers = {v["provider"] for c in catalogue["characters"]
                     for v in c["voices"]}
        self.assertEqual(providers, {"elevenlabs", "fish-audio"})

    def test_schema_file_matches_version(self):
        schema = load_json("character-voice-catalogue.schema.json")
        self.assertEqual(schema["$id"], CATALOGUE_SCHEMA)

    def test_placeholder_cannot_be_selected(self):
        catalogue = load_json("examples", "houma-cast.example.json")
        catalogue["characters"][0]["voices"][0]["status"] = "selected"
        self.assertTrue(any("placeholder" in e
                            for e in validate_catalogue(catalogue)))

    def test_credential_field_rejected(self):
        catalogue = load_json("examples", "houma-cast.example.json")
        catalogue["characters"][0]["voices"][0]["api" + "_key"] = "x"
        self.assertTrue(any("credential fields are forbidden" in e
                            for e in validate_catalogue(catalogue)))

    def test_missing_rights_rejected(self):
        catalogue = load_json("examples", "houma-cast.example.json")
        del catalogue["characters"][0]["voices"][0]["rights"]
        self.assertTrue(any("rights" in e
                            for e in validate_catalogue(catalogue)))

    def test_rights_requires_actual_json_boolean_or_null(self):
        for value in (0, 1, "true"):
            catalogue=load_json("examples", "houma-cast.example.json")
            catalogue["characters"][0]["voices"][0]["rights"]["commercial_use"]=value
            self.assertTrue(any("commercial_use" in e for e in validate_catalogue(catalogue)))

    def test_two_selected_same_provider_rejected(self):
        catalogue = load_json("examples", "houma-cast.example.json")
        amin = catalogue["characters"][0]
        for voice in amin["voices"]:
            voice["provider"] = "elevenlabs"
            voice["voice_ref"] = "ref-" + voice["voice_label"][:4]
            voice["status"] = "selected"
        self.assertTrue(any("more than one selected" in e
                            for e in validate_catalogue(catalogue)))

    def test_resolve_selected_voice(self):
        catalogue = load_json("examples", "houma-cast.example.json")
        amin = catalogue["characters"][0]
        amin["voices"][0].update(voice_ref="real-ref", status="locked")
        self.assertEqual(resolve_voice(catalogue, "houma-amin", "elevenlabs")
                         ["voice_ref"], "real-ref")
        with self.assertRaises(ValueError):
            resolve_voice(catalogue, "houma-amin", "fish-audio")
        with self.assertRaises(ValueError):
            resolve_voice(catalogue, "nobody", "elevenlabs")


class TestConfig(unittest.TestCase):
    def test_example_config_valid(self):
        self.assertEqual(validate_config(load_json("config.example.json")), [])

    def test_literal_credential_value_rejected(self):
        config = load_json("config.example.json")
        config["providers"]["elevenlabs"]["credential_env"] = "not-an-env-name!"
        self.assertTrue(any("credential_env" in e
                            for e in validate_config(config)))

    def test_unknown_provider_rejected(self):
        config = load_json("config.example.json")
        config["providers"]["other"] = {"credential_env": "OTHER_KEY"}
        self.assertTrue(any("unknown provider" in e
                            for e in validate_config(config)))


class TestTimingCues(unittest.TestCase):
    def test_example_cues_valid(self):
        doc = load_json("examples", "timing-cues.example.json")
        self.assertEqual(doc["schema_version"], CUES_SCHEMA)
        self.assertEqual(validate_cues(doc), [])

    def test_schema_file_matches_version(self):
        schema = load_json("timing-cues.schema.json")
        self.assertEqual(schema["$id"], CUES_SCHEMA)

    def test_overlapping_lines_rejected(self):
        doc = load_json("examples", "timing-cues.example.json")
        doc["lines"][1]["start_seconds"] = 1.0
        self.assertTrue(any("non-overlapping" in e for e in validate_cues(doc)))

    def test_mouth_cues_require_source(self):
        doc = load_json("examples", "timing-cues.example.json")
        del doc["lines"][0]["mouth_cue_source"]
        self.assertTrue(any("mouth_cue_source" in e
                            for e in validate_cues(doc)))

    def test_cue_outside_line_rejected(self):
        doc = load_json("examples", "timing-cues.example.json")
        doc["lines"][0]["mouth_cues"][0]["offset_seconds"] = 99.0
        self.assertTrue(any("outside line" in e for e in validate_cues(doc)))

    def test_placeholder_cues_labelled_and_bounded(self):
        cues = placeholder_mouth_cues(1.0)
        self.assertEqual(cues[-1]["shape"], "rest")
        self.assertTrue(all(0 <= c["offset_seconds"] <= 1.0 for c in cues))

    def test_cues_from_measured_timing(self):
        entries = [{"name": "l01", "start_seconds": 0.0, "end_seconds": 2.0,
                    "sha256": "abc"},
                   {"name": "l02", "start_seconds": 2.0, "end_seconds": 2.8,
                    "sha256": "def"}]
        meta = {"l01": {"character_id": "amin", "text": "صافي.",
                        "expression": "happy"},
                "l02": {"character_id": "souad", "text": "أمين؟"}}
        doc = cues_from_timing(entries, meta)
        self.assertEqual(validate_cues(doc), [])
        self.assertEqual(doc["lines"][0]["mouth_cue_source"], "placeholder")
        self.assertEqual(doc["lines"][0]["audio_sha256"], "abc")

    def test_cues_from_timing_rejects_missing_character(self):
        entries = [{"name": "l01", "start_seconds": 0.0, "end_seconds": 1.0}]
        with self.assertRaises(ValueError):
            cues_from_timing(entries, {})


if __name__ == "__main__":
    unittest.main()
