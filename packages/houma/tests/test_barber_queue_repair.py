"""Repair-pass regressions for «الطابور ديال الحلاق» (QA 2026-12-25):
captions carry speaker names, never burn stage directions, multi-speaker
shots split by time, and the white cape matches the thumbnail/script."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "barber-queue"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dot"))

import render_episode as R
from PIL import Image
import barber_props as B


def shot(sid):
    return next(s for s in R.SHOTS if s["id"] == sid)


class TestCaptions(unittest.TestCase):
    def test_silence_beat_not_burned(self):
        self.assertIsNone(R.caption_at(shot("S15"), 0.8))  # [صمت] beat
        spk, txt, *_ = R.caption_at(shot("S15"), 2.5)
        self.assertEqual(spk, "طاهر")
        self.assertNotIn("[", txt)

    def test_no_stage_directions_anywhere(self):
        for s in R.SHOTS:
            for t in (0.5, 1.5, 2.5, 3.5):
                got = R.caption_at(s, t)
                if got:
                    self.assertNotIn("[", got[1], s["id"])
                    self.assertNotIn("]", got[1], s["id"])

    def test_speaker_names_and_multi_speaker_splits(self):
        self.assertEqual(R.caption_at(shot("S01"), 1.0)[0], "الحلاق")
        self.assertEqual(R.caption_at(shot("S11"), 1.0)[0], "سعاد")
        self.assertEqual(R.caption_at(shot("S11"), 3.5)[0], "حسن")
        self.assertEqual(R.caption_at(shot("S16"), 1.0)[0], "أمين")
        self.assertEqual(R.caption_at(shot("S16"), 3.5)[0], "حسن")
        self.assertEqual(R.caption_at(shot("S21"), 0.8)[0], "أمين")
        self.assertEqual(R.caption_at(shot("S21"), 2.5)[0], "حسن")

    def test_caption_font_has_punctuation_glyphs(self):
        # Kufi lacked !/... (tofu boxes); the chosen font must render them
        # differently from the .notdef box.
        from PIL import ImageDraw
        f = R.font(48)
        im = Image.new("L", (400, 80), 0)
        d = ImageDraw.Draw(im)
        widths = {c: d.textlength(c, font=f) for c in "!.؟،:"}
        self.assertTrue(all(w > 0 for w in widths.values()))
        self.assertNotEqual(widths["!"], widths["."])


class TestCapeAndChairs(unittest.TestCase):
    def test_white_cape_is_default(self):
        frame = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
        B.draw_cape(frame, (250, 60), 300, 320)
        region = [frame.getpixel((x, y)) for x in range(180, 321, 20)
                  for y in range(200, 361, 20)]
        bright = max(region, key=lambda px: px[0] + px[1] + px[2])
        self.assertGreater(bright[0], 200)  # cream/white, not teal
        self.assertGreater(bright[2], 160)

    def test_cat_reveal_staging_both_formats(self):
        actors, cat, fx = R.shot_actors("S14")
        self.assertEqual(cat["chair"], "barber")
        self.assertTrue(cat["cape"])
        for fmt in ("H", "V"):
            self.assertAlmostEqual(cat[fmt][0], 0.50)  # centred, visible


if __name__ == "__main__":
    unittest.main()
