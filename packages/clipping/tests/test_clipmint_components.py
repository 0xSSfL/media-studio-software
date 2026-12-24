#!/usr/bin/env python3
"""Regression tests — owner review 2026-12-23 fixes 1-10.
Run: python3 -m unittest discover -s tests -v  (from package root)
Covers multilingual speech, nonverbal reactions, meaningful silence, multi-speaker.
"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from clipmint_components import (local_clips, classify_silences, edit_cuts,
    smooth_track, select_active_speaker, score_caps, caption_groups,
    remap_time, remap_words, check_cut_boundaries, audio_normalization_plan,
    associate_diarization_faces, normalize_cuts, measure_text_width,
    parse_loudness_output, validate_loudness, measure_audio_loudness,
    provenance_report, score_assessment)

def segs(texts, step=10, dur=9):
    return [{"s": i*step, "e": i*step+dur, "text": t} for i, t in enumerate(texts)]

class Test1Boundary(unittest.TestCase):
    def test_final_segment_not_exceed_max(self):
        # Segments that would overshoot hi if final segment appended blindly.
        s = [{"s": 0, "e": 18, "text": "opening line here"},
             {"s": 18, "e": 38, "text": "middle continues"},
             {"s": 38, "e": 70, "text": "final long segment ends."}]
        for c in local_clips(s, lo=15, hi=40, count=5, source_duration=70):
            self.assertLessEqual(c["end"] - c["start"], 40 + 1e-9)
            self.assertLessEqual(c["end"], 70)
    def test_tail_clamped_to_source(self):
        s = segs(["Why does this work? The secret is timing."])
        c = local_clips(s, lo=5, hi=90, count=1, source_duration=9.05)[0]
        self.assertLessEqual(c["end"], 9.05)  # +0.2 tail cannot pass source end
    def test_single_oversized_segment_clamped(self):
        s = [{"s": 0, "e": 120, "text": "one huge segment."}]
        c = local_clips(s, lo=10, hi=30, count=1, source_duration=120)[0]
        self.assertLessEqual(c["end"] - c["start"], 30 + 1e-9)

class Test2LanguageGate(unittest.TestCase):
    FR = ["Le secret du succès, ce n'est jamais le talent mais la distribution.",
          "On a testé cent vidéos et les résultats ont doublé en un mois."]
    AR = ["السر ماشي هو الموهبة، السر هو كيفاش كتوصل للناس.",
          "جربنا مية فيديو والنتائج تبدلات في شهر واحد."]
    def test_french_not_boosted_by_english_keywords(self):
        fr = local_clips(segs(self.FR), lo=15, hi=40, count=1, language="fr")[0]
        en = local_clips(segs(self.FR), lo=15, hi=40, count=1, language="en")[0]
        self.assertEqual(fr["sub"]["Hook"], 50)          # neutral, not boosted
        self.assertNotEqual(en["sub"]["Hook"], 50)       # English rules only in en
    def test_arabic_darija_neutral_not_penalised(self):
        ar = local_clips(segs(self.AR), lo=15, hi=40, count=1, language="ar")[0]
        self.assertEqual(ar["sub"]["Hook"], 50)
    def test_configured_keywords_apply(self):
        c = local_clips(segs(self.FR), lo=15, hi=40, count=1, language="fr",
                        hook_words=["secret", "jamais"])[0]
        self.assertGreater(c["sub"]["Hook"], 50)

class Test3Silence(unittest.TestCase):
    def test_dead_air_removable(self):
        # FIXES2 #3 breaking change: no context = uncertain, NOT removable.
        c = classify_silences([(5.0, 6.5)])[0]
        self.assertFalse(c["removable"]); self.assertEqual(c["classification"], "uncertain")
        c2 = classify_silences([(5.0, 6.5)], events=[])[0]  # context checked
        self.assertTrue(c2["removable"])
    def test_pre_payoff_pause_protected(self):
        c = classify_silences([(5.0, 5.8)], events=[{"t": 5.9, "type": "payoff"}])[0]
        self.assertFalse(c["removable"]); self.assertIn("suspense", c["reason"])
    def test_laughter_adjacent_protected(self):
        c = classify_silences([(5.0, 5.7)], events=[{"t": 5.8, "type": "laughter"}])[0]
        self.assertFalse(c["removable"])
    def test_speaker_change_pause_protected(self):
        words = [{"s": 4.0, "e": 5.0, "w": "alors", "speaker": "A"},
                 {"s": 5.7, "e": 6.5, "w": "exactement", "speaker": "B"}]
        c = classify_silences([(5.0, 5.7)], words=words)[0]
        self.assertFalse(c["removable"])
    def test_edit_cuts_keeps_meaningful_pause(self):
        words = [{"s": 0, "e": 5.0, "w": "wait", "speaker": "A"},
                 {"s": 5.8, "e": 9.0, "w": "boom", "speaker": "A"}]
        cuts = edit_cuts(0, 10, words, [(5.0, 5.8)],
                         events=[{"t": 5.9, "type": "payoff"}])
        self.assertEqual(cuts, [])
        cuts2 = edit_cuts(0, 10, words, [(5.0, 6.5)])  # uncertain: not cut
        self.assertEqual(cuts2, [])
        cuts3 = edit_cuts(0, 10, words, [(5.0, 6.5)], events=[])  # confirmed
        self.assertTrue(cuts3)

class Test4CameraCut(unittest.TestCase):
    def test_large_jump_no_scene_evidence_no_snap(self):
        sm = smooth_track([{"t": 0, "x": 0.2}, {"t": 0.5, "x": 0.8, "confidence": 0.95}])
        self.assertFalse(sm[1]["cut"]); self.assertLess(sm[1]["x"], 0.8)
    def test_snap_with_scene_and_confidence(self):
        sm = smooth_track([{"t": 0, "x": 0.2},
                           {"t": 0.5, "x": 0.8, "scene_cut": True, "confidence": 0.9}])
        self.assertTrue(sm[1]["cut"]); self.assertEqual(sm[1]["x"], 0.8)
    def test_low_confidence_no_snap(self):
        sm = smooth_track([{"t": 0, "x": 0.2},
                           {"t": 0.5, "x": 0.8, "scene_cut": True, "confidence": 0.3}])
        self.assertFalse(sm[1]["cut"])

class Test5ActiveSpeaker(unittest.TestCase):
    def test_smaller_speaking_face_wins(self):
        faces = [{"id": "big", "size": 0.40, "speaking_prob": 0.05, "mouth_motion": 0.02},
                 {"id": "small", "size": 0.15, "speaking_prob": 0.92, "mouth_motion": 0.85}]
        self.assertEqual(select_active_speaker(faces)["id"], "small")
    def test_diarization_overrides_size(self):
        faces = [{"id": "A", "size": 0.40}, {"id": "B", "size": 0.10}]
        self.assertEqual(select_active_speaker(faces, audio_speaker="B")["id"], "B")
    def test_size_only_fallback(self):
        faces = [{"id": "A", "size": 0.40}, {"id": "B", "size": 0.10}]
        self.assertEqual(select_active_speaker(faces)["id"], "A")

class Test6ScoreCaps(unittest.TestCase):
    def test_ai_none_cannot_reach_elite(self):
        score, caps = score_caps(97, hook=90, context=90, payoff=90, value=90, ai=None,
                                 research_live=True)
        self.assertLessEqual(score, 89)
        self.assertTrue(any("missing" in c for c in caps))
    def test_elite_with_ai_evidence(self):
        score, _ = score_caps(97, hook=90, context=90, payoff=90, value=90, ai=90,
                              research_live=True)
        self.assertGreaterEqual(score, 90)
    def test_weak_hook_still_capped(self):
        score, _ = score_caps(95, hook=40, context=80, payoff=80, value=80, ai=90)
        self.assertEqual(score, 74)

class Test7Captions(unittest.TestCase):
    def words(self, text, step=0.4):
        return [{"w": w, "s": i*step, "e": i*step+step-0.05}
                for i, w in enumerate(text.split())]
    def test_reading_speed_splits_fast_speech(self):
        fast = self.words("this is an extremely fast spoken sentence indeed", step=0.12)
        groups = caption_groups(fast, per=10, language="en")
        # FIXES2 #1: intervals never overlap; unsatisfiable reading hold is
        # truncated + flagged (cps_actual reported), never faked by overlap.
        for a, b in zip(groups, groups[1:]):
            self.assertLessEqual(a["e"], b["s"] + 1e-9)
        self.assertTrue(any(g["hold_truncated"] and g["cps_actual"] > 20 for g in groups))
        self.assertGreater(len(groups), 1)
    def test_width_limit(self):
        groups = caption_groups(self.words("internationalisation disproportionately"), per=10)
        self.assertGreaterEqual(len(groups), 1)
        for g in groups:
            if len(g["ws"]) > 1:
                self.assertLessEqual(len(" ".join(w["w"] for w in g["ws"])), 42)
    def test_phrase_boundary_conjunction_fr(self):
        groups = caption_groups(self.words("on publie chaque jour mais personne ne regarde"),
                                per=10, language="fr")
        starts = [g["ws"][0]["w"] for g in groups]
        self.assertIn("mais", starts)
    def test_arabic_rtl_grouping(self):
        groups = caption_groups(self.words("هاد الشهر نوبتي آ خديجة والله"), per=3, language="ar")
        self.assertTrue(groups)
        self.assertEqual(sum(len(g["ws"]) for g in groups), 6)

class Test8WeakSignals(unittest.TestCase):
    def test_keyword_stuffed_filler_not_outrank_genuine(self):
        stuffed = "secret secret secret money money never never truth truth hack hack 100 200 300."
        genuine = "Why did our best video fail? We changed one thing and it worked."
        s = segs([stuffed, "um uh um uh filler continues here today.",
                  genuine, "The payoff was distribution, not talent at all."])
        clips = local_clips(s, lo=15, hi=25, count=2, language="en")
        self.assertTrue(clips)
        # Genuine hook segment (start=20) must be selected; stuffed (start=0)
        # must not be the top clip purely on keyword/number frequency.
        self.assertIn(20, [c["start"] for c in clips])
        self.assertNotEqual(clips[0]["start"], 0)
    def test_keyword_bonus_capped(self):
        many = " ".join(["secret", "money", "never", "truth", "hack", "crazy",
                         "insane", "million", "worst", "best"]) + "."
        c = local_clips(segs([many]), lo=5, hi=90, count=1, language="en")[0]
        self.assertLessEqual(c["sub"]["Hook"], 45 + 16 + 4)

class Test9Nonverbal(unittest.TestCase):
    def test_silent_reaction_selected(self):
        s = [{"s": 0, "e": 20, "text": "", "visual": 95, "reaction": 92},
             {"s": 20, "e": 40, "text": "some ordinary talking continues here."}]
        clips = local_clips(s, lo=15, hi=25, count=2, language="en")
        self.assertTrue(clips)
        self.assertEqual(clips[0]["start"], 0)       # reaction wins, no transcript
        self.assertGreaterEqual(clips[0]["sub"]["Hook"], 90)
    def test_no_quotable_sentence_required(self):
        s = [{"s": 0, "e": 18, "text": "hmm", "visual": 88, "audio": 85}]
        clips = local_clips(s, lo=10, hi=30, count=1, language="ar")
        self.assertTrue(clips)

class Test10Preservation(unittest.TestCase):
    WORDS = [{"s": 10.0, "e": 10.5, "w": "hello"}, {"s": 12.0, "e": 12.6, "w": "world"},
             {"s": 15.0, "e": 15.4, "w": "again"}]
    CUTS = [(11.0, 11.8)]  # dead air between hello/world
    def test_remap_exact(self):
        self.assertEqual(remap_time(10.0, 10.0, self.CUTS), 0.0)
        self.assertEqual(remap_time(12.0, 10.0, self.CUTS), 1.2)   # 2.0 - 0.8 removed
        self.assertEqual(remap_time(15.0, 10.0, self.CUTS), 4.2)
    def test_remap_words_preserve_speech(self):
        out = remap_words(self.WORDS, 10.0, 16.0, self.CUTS)
        self.assertEqual([w["w"] for w in out], ["hello", "world", "again"])
        for w in out:  # durations unchanged, source times retained
            self.assertAlmostEqual(w["e"]-w["s"], w["src_e"]-w["src_s"], places=3)
    def test_word_overlapping_cut_dropped_not_truncated(self):
        words = self.WORDS + [{"s": 11.5, "e": 12.1, "w": "partial"}]
        out = remap_words(words, 10.0, 16.0, self.CUTS)
        self.assertNotIn("partial", [w["w"] for w in out])
    def test_cut_boundary_violations_detected(self):
        self.assertTrue(check_cut_boundaries(self.WORDS, [(10.2, 10.4)]))
        self.assertFalse(check_cut_boundaries(self.WORDS, self.CUTS))
    def test_edit_cuts_never_truncate_words(self):
        cuts = edit_cuts(10.0, 16.0, self.WORDS, [(10.4, 12.2)])  # silence claim overlaps words
        self.assertFalse(check_cut_boundaries(self.WORDS, cuts))
    def test_loudnorm_plan(self):
        plan = audio_normalization_plan()
        self.assertEqual(plan["target_lufs"], -16.0)
        self.assertIn("loudnorm=I=-16.0:TP=-1.5", plan["ffmpeg_filter"])

if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestFixes2CaptionOverlapWidth(unittest.TestCase):
    def words(self, text, step=0.15):
        return [{"w": w, "s": i*step, "e": i*step+step-0.02}
                for i, w in enumerate(text.split())]
    def test_intervals_never_overlap(self):
        groups = caption_groups(self.words("one two three four five six seven eight"),
                                per=2, language="en")
        for a, b in zip(groups, groups[1:]):
            self.assertLessEqual(a["e"], b["s"] + 1e-9)
        self.assertTrue(any(g["hold_truncated"] for g in groups))  # conflict explicit
    def test_measured_width_splits_overflow(self):
        groups = caption_groups(self.words("internationalisation disproportionately complicated"),
                                per=10, language="en", max_width_px=300, font_size=48)
        self.assertGreater(len(groups), 1)
        for g in groups:
            if len(g["ws"]) > 1:
                self.assertLessEqual(g["width_px"], 300)
    def test_measure_width_arabic_documented(self):
        m = measure_text_width("هاد الشهر نوبتي", font_size=48, language="ar")
        self.assertGreater(m["width_px"], 0); self.assertIn("Arabic", m["method"])
    def test_single_long_word_flagged_not_clipped(self):
        groups = caption_groups(self.words("internationalisation"), per=10,
                                max_width_px=100, font_size=48)
        self.assertTrue(groups[0]["width_overflow"])

class TestFixes2InBoundarySignals(unittest.TestCase):
    def test_outside_event_does_not_boost(self):
        base = [{"s": 0, "e": 20, "text": "ordinary talking here today."},
                {"s": 20, "e": 40, "text": "more ordinary talking follows."}]
        outside = [dict(base[0], visual=99, visual_t=35.0,
                        visual_source="autonomous", visual_method="motion"), base[1]]
        c_out = local_clips(outside, lo=15, hi=25, count=1)[0]
        c_base = local_clips(base, lo=15, hi=25, count=1)[0]
        if c_out["start"] == 0:
            self.assertEqual(c_out["heuristic_score"], c_base["heuristic_score"])
            self.assertIsNone(c_out["visual"])
    def test_inside_event_counts_boundary_inclusive(self):
        s = [{"s": 0, "e": 20, "text": "", "visual": 95, "visual_t": 20.0,
              "visual_source": "autonomous", "visual_method": "reaction-detector"}]
        c = local_clips(s, lo=15, hi=25, count=1, source_duration=20)[0]
        self.assertEqual(c["visual"], 95)
    def test_global_event_outside_ignored(self):
        s = [{"s": 0, "e": 20, "text": "ordinary talking here today."}]
        c = local_clips(s, lo=15, hi=25, count=1,
                        events=[{"t": 99, "type": "reaction", "score": 99}])[0]
        self.assertIsNone(c["visual"])

class TestFixes2SilenceUncertain(unittest.TestCase):
    def test_missing_context_uncertain(self):
        c = classify_silences([(5.0, 7.0)])[0]
        self.assertEqual(c["classification"], "uncertain"); self.assertFalse(c["removable"])
    def test_confirmed_dead_air_removable(self):
        c = classify_silences([(5.0, 7.0)], confirmed_dead_air=[(5.0, 7.0)])[0]
        self.assertTrue(c["removable"])
    def test_edit_cuts_only_confirmed(self):
        words = [{"s": 0, "e": 5.0, "w": "hello"}, {"s": 7.0, "e": 9.0, "w": "world"}]
        self.assertEqual(edit_cuts(0, 10, words, [(5.0, 7.0)]), [])
        self.assertTrue(edit_cuts(0, 10, words, [(5.0, 7.0)],
                                  confirmed_dead_air=[(5.0, 7.0)]))

class TestFixes2Association(unittest.TestCase):
    def tracks(self):
        return [{"id": "faceA", "samples": [{"t": t, "speaking_prob": 0.9, "mouth_motion": 0.8}
                                            for t in (1, 2, 3)] +
                                           [{"t": t, "speaking_prob": 0.05, "mouth_motion": 0.02}
                                            for t in (11, 12, 13)]},
                {"id": "faceB", "samples": [{"t": t, "speaking_prob": 0.05, "mouth_motion": 0.02}
                                            for t in (1, 2, 3)] +
                                           [{"t": t, "speaking_prob": 0.9, "mouth_motion": 0.8}
                                            for t in (11, 12, 13)]}]
    DIAR = [{"speaker": "SPK1", "s": 0, "e": 5}, {"speaker": "SPK2", "s": 10, "e": 15}]
    def test_association_mapping(self):
        a = associate_diarization_faces(self.DIAR, self.tracks())
        self.assertEqual(a["mapping"]["SPK1"]["face_id"], "faceA")
        self.assertEqual(a["mapping"]["SPK2"]["face_id"], "faceB")
        self.assertEqual(a["unassociated_speakers"], [])
    def test_mismatch_unassociated(self):
        diar = self.DIAR + [{"speaker": "SPK3", "s": 20, "e": 25}]  # no face activity
        a = associate_diarization_faces(diar, self.tracks())
        self.assertIn("SPK3", a["unassociated_speakers"])
    def test_active_speaker_via_association_not_size(self):
        a = associate_diarization_faces(self.DIAR, self.tracks())
        faces = [{"id": "faceA", "size": 0.5}, {"id": "faceB", "size": 0.1}]
        self.assertEqual(select_active_speaker(faces, audio_speaker="SPK2",
                                               association=a)["id"], "faceB")
        # Unassociated diarization id: no bonus, size fallback, honest unknown.
        self.assertEqual(select_active_speaker(faces, audio_speaker="SPK9",
                                               association=a)["id"], "faceA")

class TestFixes2NormalizeCuts(unittest.TestCase):
    def test_merge_clamp_drop(self):
        self.assertEqual(normalize_cuts([(5, 7), (6, 9), (9, 10), (-3, 1), (20, 20)],
                                        lo=0, hi=15),
                         [(0, 1), (5, 10)])
    def test_remap_overlapping_cuts_exact(self):
        cuts = [(11.0, 12.0), (11.5, 13.0)]  # merged removal = 2.0s, not 2.5s
        self.assertEqual(remap_time(15.0, 10.0, cuts), 3.0)
        words = [{"s": 14.0, "e": 14.5, "w": "kept"}]
        out = remap_words(words, 10.0, 16.0, cuts)
        self.assertEqual(out[0]["s"], 2.0)

class TestFixes2Loudness(unittest.TestCase):
    FIXTURE = """[Parsed_loudnorm_0 @ 0x0] {\n\t"input_i" : "-16.20",\n\t"input_tp" : "-1.80",\n\t"input_lra" : "5.0"\n}"""
    def test_parse_and_validate_pass(self):
        m = parse_loudness_output(self.FIXTURE)
        self.assertEqual(m["integrated_lufs"], -16.20)
        self.assertTrue(validate_loudness(m)["pass"])
    def test_validate_fail_peak_and_missing(self):
        self.assertFalse(validate_loudness({"integrated_lufs": -16.0,
                                            "true_peak_db": -0.5})["pass"])
        self.assertFalse(validate_loudness(None)["pass"])  # unverified != pass
        self.assertFalse(validate_loudness({"integrated_lufs": -20.0,
                                            "true_peak_db": -3.0})["pass"])
    def test_real_rendered_tone_measured(self):
        import os, subprocess, tempfile, shutil
        if not shutil.which("ffmpeg"): self.skipTest("ffmpeg unavailable")
        with tempfile.TemporaryDirectory() as d:
            raw, norm = os.path.join(d, "raw.wav"), os.path.join(d, "norm.wav")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                            "-i", "sine=frequency=440:duration=3", "-af", "volume=0.5",
                            raw], check=True)
            plan = audio_normalization_plan()
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", raw,
                            "-af", plan["ffmpeg_filter"], norm], check=True)
            m = measure_audio_loudness(norm)
            self.assertIsNotNone(m)
            v = validate_loudness(m)
            self.assertTrue(v["pass"], v)

class TestFixes2Provenance(unittest.TestCase):
    def test_manual_signal_flagged_and_disclosed(self):
        s = [{"s": 0, "e": 20, "text": "", "visual": 95, "visual_t": 5,
              "visual_source": "manual", "visual_method": "hand-picked"}]
        c = local_clips(s, lo=15, hi=25, count=1)[0]
        self.assertTrue(c["manual_signals"])
        r = provenance_report([c])
        self.assertTrue(r["manual_supplied"]); self.assertEqual(r["manual"], 1)
    def test_unknown_provenance_not_assumed_autonomous(self):
        s = [{"s": 0, "e": 20, "text": "", "visual": 95}]
        c = local_clips(s, lo=15, hi=25, count=1)[0]
        self.assertEqual(c["signal_provenance"][0]["source"], "unknown")
    def test_speaker_probability_provenance(self):
        faces = [{"id": "A", "size": 0.2, "speaking_prob": 0.9,
                  "speaking_prob_source": "manual"}]
        self.assertTrue(select_active_speaker(faces)["manual_signals"])
    def test_scene_cut_provenance(self):
        sm = smooth_track([{"t": 0, "x": 0.2},
                           {"t": 0.5, "x": 0.8, "scene_cut": True, "confidence": 0.9,
                            "scene_cut_source": "autonomous"}])
        self.assertEqual(sm[1]["scene_cut_source"], "autonomous")

class TestFixes2ScoreSeparation(unittest.TestCase):
    def test_fields_distinct_never_merged(self):
        a = score_assessment(97, hook=90, context=90, payoff=90, value=90, ai=None)
        self.assertLessEqual(a["heuristic_score"], 89)
        self.assertIsNone(a["measured_confidence"])
        self.assertIsNone(a["audience_performance"])
        self.assertFalse(a["elite"])
    def test_clip_output_separation(self):
        s = [{"s": 0, "e": 20, "text": "Why does this work? The secret is timing."}]
        c = local_clips(s, lo=15, hi=25, count=1)[0]
        self.assertEqual(c["heuristic_score"], c["score"])
        self.assertIsNone(c["measured_confidence"])
        self.assertIsNone(c["audience_performance"])
