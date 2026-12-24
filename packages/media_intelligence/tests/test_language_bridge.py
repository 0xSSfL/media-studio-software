#!/usr/bin/env python3
"""Tests for language_bridge.py (routing, Darija adapter interface,
timestamp bridge, story-state ledger, overlap rescue, engine pins).

Stdlib only; inference is fixture/mocked -- no model, network or
download is involved. Integrated 2026-12-24 (sync audit Lane B) from
the viral-clipping production-execution proposal tests (18 tests),
plus fixture-adapter and pin tests added at integration.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "language_bridge", PKG / "language_bridge.py")
lb = importlib.util.module_from_spec(_spec)
sys.modules["language_bridge"] = lb  # dataclasses resolve annotations via it
_spec.loader.exec_module(lb)
FIHRIA_CAPABILITIES = lb.FIHRIA_CAPABILITIES
bridge_phrase = lb.bridge_phrase
normalise_adapter_output = lb.normalise_adapter_output
normalise_lang = lb.normalise_lang
rescue_decision = lb.rescue_decision
route_segment = lb.route_segment
select_rescue_windows = lb.select_rescue_windows
validate_ledger = lb.validate_ledger

class TestRouting(unittest.TestCase):
    def test_darija_not_merged_with_msa(self):
        self.assertEqual(normalise_lang("ar-MA"), "ary")
        self.assertEqual(normalise_lang("ar"), "ar")

    def test_darija_routes_to_fihria_with_whisper_compare(self):
        d = route_segment({"ary": 0.82, "fr": 0.10})
        self.assertEqual(d.engine, "fihria-darija")
        self.assertEqual(d.compare_with, "whisper-turbo")
        self.assertTrue(d.preserve_register)

    def test_french_routes_to_whisper_with_hint(self):
        d = route_segment({"fr": 0.9, "en": 0.05})
        self.assertEqual((d.engine, d.language_hint), ("whisper-turbo", "fr"))

    def test_code_switch_dual_compare(self):
        d = route_segment({"ary": 0.45, "fr": 0.40})
        self.assertTrue(d.code_switch)
        self.assertEqual(d.engine, "dual-compare")
        self.assertTrue(d.preserve_register)

    def test_unknown_and_low_confidence_are_honest(self):
        self.assertEqual(route_segment(None).language, "unknown")
        self.assertIsNone(route_segment({}).language_hint)
        self.assertEqual(route_segment({"en": 0.2}).engine, "dual-compare")


class TestAdapter(unittest.TestCase):
    def test_unclaimed_word_timestamps_stripped_and_flagged(self):
        segs, errs = normalise_adapter_output(
            [{"start": 1, "end": 3, "text": "واخا صافي",
              "words": [{"w": "واخا", "s": 1, "e": 2}], "confidence": 0.9}],
            FIHRIA_CAPABILITIES, intervals=[(0.5, 3.5)])
        self.assertEqual(errs, [])
        self.assertIsNone(segs[0]["words"])
        self.assertIsNone(segs[0]["confidence"])
        self.assertTrue(segs[0]["provenance"]["flags"])
        self.assertTrue(segs[0]["provenance"]["provisional"])

    def test_outside_vad_and_empty_rejected(self):
        segs, errs = normalise_adapter_output(
            [{"start": 10, "end": 12, "text": "x"},
             {"start": 1, "end": 2, "text": "  "}],
            FIHRIA_CAPABILITIES, intervals=[(0, 5)])
        self.assertEqual(segs, [])
        self.assertEqual(len(errs), 2)


class TestBridge(unittest.TestCase):
    WORDS = [{"w": "واخا", "s": 10.2, "e": 10.6},
             {"w": "صافي", "s": 10.7, "e": 11.1},
             {"w": "يلا", "s": 11.2, "e": 11.5}]

    def test_aligned_phrase_bounds_from_whisper(self):
        p = bridge_phrase("واخا صافي", (10.0, 12.0), self.WORDS)
        self.assertEqual(p["timing_source"], "whisper-aligned")
        self.assertEqual((p["start"], p["end"]), (10.2, 11.1))
        self.assertIsNone(p["word_timestamps"])  # never invented
        self.assertEqual(p["provenance"]["text_source"], "fihria-darija")

    def test_weak_alignment_phrase_fallback_whole_vad(self):
        p = bridge_phrase("شي حاجة أخرى تماما", (10.0, 12.0), self.WORDS)
        self.assertEqual(p["timing_source"], "vad-interval-fallback")
        self.assertEqual((p["start"], p["end"]), (10.0, 12.0))
        self.assertEqual(p["uncertainty"], "high")
        self.assertIsNone(p["word_timestamps"])

    def test_no_whisper_words_fallback_and_text_unmutated(self):
        p = bridge_phrase("واخا، صافي!", (3.0, 5.0), [])
        self.assertEqual(p["text"], "واخا، صافي!")
        self.assertEqual(p["alignment_ratio"], 0.0)

    def test_diacritics_normalised_for_alignment_only(self):
        words = [{"w": "واخا", "s": 0.1, "e": 0.5}]
        p = bridge_phrase("وَاخَا", (0.0, 1.0), words)
        self.assertEqual(p["timing_source"], "whisper-aligned")
        self.assertEqual(p["text"], "وَاخَا")


def good_ledger():
    return {"source_id": "vod-1",
            "entities": [{"id": "p1", "kind": "person", "name": "Player One"},
                         {"id": "bank", "kind": "location", "name": "Bank"}],
            "events": [{"id": "e1", "kind": "promise", "summary": "split loot",
                        "entity_ids": ["p1"], "t_start": 10, "t_end": 14,
                        "evidence": [{"t_start": 10, "t_end": 14,
                                      "ref": "clip:10-14", "kind": "speech"}]},
                       {"id": "e2", "kind": "money", "summary": "got paid",
                        "entity_ids": ["p1", "bank"], "t_start": 900,
                        "t_end": 905, "amount": 50000, "currency": "USD",
                        "evidence": [{"t_start": 900, "ref": "hud:900",
                                      "kind": "hud"}]}],
            "threads": [{"id": "t1", "title": "loot split",
                         "status": "unresolved", "opened_by_event": "e1"}]}


class TestLedger(unittest.TestCase):
    def test_valid_ledger(self):
        self.assertEqual(validate_ledger(good_ledger()), [])

    def test_evidence_required(self):
        led = good_ledger(); led["events"][0]["evidence"] = []
        self.assertTrue(any("no evidence" in e for e in validate_ledger(led)))

    def test_causation_needs_own_evidence(self):
        led = good_ledger()
        led["events"][1]["caused_by"] = {"event_id": "e1"}
        self.assertTrue(any("causation" in e for e in validate_ledger(led)))
        led["events"][1]["caused_by"]["evidence"] = [
            {"t_start": 899, "ref": "speech:899"}]
        self.assertEqual(validate_ledger(led), [])

    def test_money_and_refs_and_thread_rules(self):
        led = good_ledger()
        del led["events"][1]["currency"]
        led["events"][0]["entity_ids"] = ["ghost"]
        led["threads"][0]["status"] = "resolved"
        errs = validate_ledger(led)
        self.assertEqual(len(errs), 3)


class TestRescue(unittest.TestCase):
    MESSY_IMPORTANT = {"start": 100, "end": 112, "overlap_ratio": 0.4,
                       "active_speakers": 3, "disagreement": 0.7,
                       "mean_confidence": 0.3, "importance": 0.9}

    def test_trigger_with_plan_and_unknown_attribution(self):
        d = rescue_decision(self.MESSY_IMPORTANT)
        self.assertTrue(d.trigger)
        self.assertEqual(d.attribution, "unknown")
        self.assertEqual(d.plan["context_start"], 95.0)
        self.assertIn("separate_only_if_diarization_shows_overlap",
                      d.plan["steps"])

    def test_clean_or_unimportant_not_rescued(self):
        self.assertFalse(rescue_decision(
            {"start": 0, "end": 5, "importance": 0.95}).trigger)
        d = rescue_decision({**self.MESSY_IMPORTANT, "importance": 0.1})
        self.assertFalse(d.trigger)
        self.assertTrue(any("budget" in r for r in d.reasons))

    def test_budget_selection_reports_skipped(self):
        wins = [{**self.MESSY_IMPORTANT, "start": i * 100,
                 "end": i * 100 + 60} for i in range(5)]
        sel, skipped = select_rescue_windows(wins, max_windows=8,
                                             max_seconds=130)
        self.assertEqual(len(sel), 2)
        self.assertEqual(len(skipped), 3)
        self.assertTrue(all(s["reason"] for s in skipped))



class FixtureDarijaAdapter(lb.DarijaAdapter):
    """Mocked inference: canned segments per VAD interval, no model."""

    def __init__(self, texts):
        self.texts = texts

    def transcribe(self, wav_path, intervals):
        return [{"start": a, "end": b, "text": t}
                for (a, b), t in zip(intervals, self.texts)]


class TestFixtureAdapterEndToEnd(unittest.TestCase):
    def test_route_transcribe_normalise_bridge(self):
        decision = route_segment({"ary": 0.9, "fr": 0.05})
        self.assertEqual(decision.engine, "fihria-darija")
        intervals = [(10.0, 12.0), (20.0, 23.0)]
        adapter = FixtureDarijaAdapter(["واخا صافي", "شي حاجة أخرى"])
        raw = adapter.transcribe("fixture.wav", intervals)
        segs, errs = normalise_adapter_output(
            raw, adapter.capabilities, intervals=intervals)
        self.assertEqual(errs, [])
        self.assertEqual(len(segs), 2)
        words = [{"w": "واخا", "s": 10.2, "e": 10.6},
                 {"w": "صافي", "s": 10.7, "e": 11.1}]
        aligned = bridge_phrase(segs[0]["text"], intervals[0], words)
        self.assertEqual(aligned["timing_source"], "whisper-aligned")
        fallback = bridge_phrase(segs[1]["text"], intervals[1], words)
        self.assertEqual(fallback["timing_source"], "vad-interval-fallback")
        self.assertEqual(fallback["uncertainty"], "high")
        self.assertIsNone(fallback["word_timestamps"])

    def test_base_adapter_refuses_to_invent_inference(self):
        with self.assertRaises(NotImplementedError):
            lb.DarijaAdapter().transcribe("x.wav", [(0.0, 1.0)])


class TestEnginePins(unittest.TestCase):
    def test_fihria_pin_is_exact_and_licence_clean(self):
        pin = lb.engine_pin("fihria-darija")
        self.assertEqual(pin["revision"],
                         "9214202587e33a5d26772567df96ab529b5e5343")
        self.assertIn("Apache-2.0", pin["licence"])
        self.assertEqual(sum(f["bytes"] for f in pin["files"]), 720682240)
        for f in pin["files"]:
            self.assertEqual(len(f["sha256"]), 64)
        self.assertIn("9199", pin["runtime"])

    def test_silero_pin_and_unknown_engine(self):
        pin = lb.engine_pin("silero-vad")
        self.assertEqual(pin["licence"], "MIT")
        self.assertIn("5cd7945676eb32225748052e2e6a0580e4686a08",
                      pin["revision"])
        with self.assertRaises(KeyError):
            lb.engine_pin("no-such-engine")

    def test_capabilities_claim_no_timestamps_or_confidence(self):
        self.assertFalse(FIHRIA_CAPABILITIES.word_timestamps)
        self.assertFalse(FIHRIA_CAPABILITIES.confidence)
        self.assertTrue(FIHRIA_CAPABILITIES.provisional)


if __name__ == "__main__":
    unittest.main()
