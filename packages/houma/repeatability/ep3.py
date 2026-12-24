#!/usr/bin/env python3
"""Houma EP3 «الدفتر ما كيكدبش» — Phase E repeatability proof.

Second distinct story (PREMISES.md P2, recommended EP3), 45-75s vertical.
REUSES production/renderer.py + production/episode.py wholesale (beats,
gestures, props, captions, audio synth, chunk render, assemble) by
monkey-patching only the line table + voice-stem path. assets-v2 cast and
environments plates unchanged; NO redesign, G0 ($0 cash).

New in this episode only: script/beats below, 22 temporary voice stems
(same voices as EP2, modular by filename), and TWO code-drawn inserts
(scale+notebook-under-it, open ledger). Zero new raster/image assets.

Usage:
  python3 ep3.py voices            # per-line TTS stems -> voice/
  python3 ep3.py timing            # beat timings / total duration
  python3 ep3.py chunk F0 F1 SEG   # foreground chunk render
  python3 ep3.py assemble SEG...   # master 1080 + lightweight 720 + SRT
  python3 ep3.py thumb             # thumbnail + mobile proof
  python3 ep3.py stills T...       # self-check frames -> stills/
"""
import json, math, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROD = HERE.parent / "production"
sys.path.insert(0, str(PROD))

import episode as EP                      # noqa: E402  (renderer via episode)
from episode import B, draw_cat, draw_notebook, draw_envelope, FONT  # noqa: E402
from lines import VOICES                  # noqa: E402  same temporary voices
from renderer import (Char, camera_frame, plate_to_frame, plate_scale,  # noqa: E402
                      redraw_grip_hand, W, H, FPS, OUTL)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import numpy as np                        # noqa: E402

OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
VOICE = HERE / "voice"; VOICE.mkdir(exist_ok=True)

# (id, speaker, Darija text, expression, gesture) — phrase-length lines
LINES = [
 ("e01","hassan","هنا... باش ما يضيعش.","happy","notebook_pat"),
 ("e02","amin","صباح الخير! اليوم نخلص الكريدي كامل.","happy","chest"),
 ("e03","hassan","أمين غادي يخلص؟ الحومة، سمعتو؟","shocked","spread"),
 ("e04","amin","غير جيب الدفتر، وحسب معايا.","neutral","finger"),
 ("e05","hassan","الدفتر... كان هنا.","shocked","scratch"),
 ("e06","souad","شنو ضاع عاوتاني؟","suspicious","point_amin"),
 ("e07","hassan","الدفتر ما كيكدبش... غير هو تخبى.","happy","shrug"),
 ("e08","amin","أنا عارف حسابي: جوج أتاي وخبيزة. صافي.","happy","finger"),
 ("e09","hassan","والسكر؟ والحليب ديال البارح؟","suspicious","point_amin"),
 ("e10","amin","الحليب كان... هدية؟","neutral","grin"),
 ("e11","souad","أول حاجة: حتى واحد ما يزيد من راسو.","neutral","point_amin"),
 ("e12","taher","أنا عندي التواصيل من ألفين وتسعتاش.","neutral","envelope"),
 ("e13","hassan","الطاهر، هادوك قدام على الحومة كاملة.","happy","spread"),
 ("e14","taher","بالضبط. الورقة ما كتنساش.","neutral","glasses"),
 ("e15","souad","أمين: أتاي جوج، السكر واحد، والحليب ماشي هدية.","neutral","point_amin"),
 ("e16","amin","صافي... غير ما تحسبوش قدام كلشي.","sad","chest"),
 ("e17","hassan","الكريدي ماشي عيب أولدي. العيب تنسى شكون وقف معاك.","happy","tea_give"),
 ("e18","souad","حسن... شنو هادا تحت الميزان؟","suspicious","point_amin"),
 ("e19","hassan","آه! حطيتو هنا... باش ما يضيعش.","happy","scratch"),
 ("e20","amin","والدفتر شنو كيقول؟","suspicious","tilt"),
 ("e21","hassan","كيقول خلصتي النص. والباقي... على الحومة.","happy","notebook_pat"),
 ("e22","souad","الدفتر ما كيكدبش. غير مولاه كيرحم.","neutral","deadpan"),
]
LINE = {l[0]: l for l in LINES}
TXT = {l[0]: l[2] for l in LINES}

# ---- patch episode.py onto EP3 lines/stems/out (no production edits) ----
EP.LINE = LINE
EP.OUT = OUT
EP._dur, EP._env = {}, {}
EP._cache_file = VOICE / "timing.json"
EP._raw_dur = (json.loads(EP._cache_file.read_text())
               if EP._cache_file.exists() else {})
EP.stem_path = lambda lid, spk: VOICE / f"{lid}-{spk}.mp3"

# ---- NEW drawn inserts (2): scale with notebook under it; open ledger ----
def _scale_insert(u, reveal):
    frame, _ = camera_frame("01-street-hanout-wide-morning.webp",
                            (660, 1050, 1.9))
    d = ImageDraw.Draw(frame)
    # counter
    d.rectangle([60, 1400, 1020, 1920], fill=(146, 96, 54, 255),
                outline=OUTL + (255,), width=8)
    d.rectangle([60, 1400, 1020, 1480], fill=(110, 70, 38, 255),
                outline=OUTL + (255,), width=6)
    # notebook slides under (plant) / out from under (reveal) the scale
    slide = EP.ease(EP.clamp01(u * 1.5))
    nx = 360 + slide * 280 if not reveal else 640 - slide * 300
    draw_notebook(ImageDraw.Draw(frame), nx, 1285, 950)
    d = ImageDraw.Draw(frame)
    # hanout scale: pillar, dial, pan
    d.rectangle([640, 900, 690, 1400], fill=(90, 96, 108, 255),
                outline=OUTL + (255,), width=6)
    d.ellipse([520, 640, 810, 930], fill=(250, 246, 236, 255),
              outline=OUTL + (255,), width=10)
    for i in range(9):
        a = math.radians(210 - i * 30)
        d.line([665 + math.cos(a) * 105, 785 - math.sin(a) * 105,
                665 + math.cos(a) * 128, 785 - math.sin(a) * 128],
               fill=OUTL + (255,), width=7)
    na = math.radians(150 - 90 * (slide if reveal else 1 - slide))
    d.line([665, 785, 665 + math.cos(na) * 112, 785 - math.sin(na) * 112],
           fill=(190, 50, 40, 255), width=10)
    d.ellipse([648, 768, 682, 802], fill=OUTL + (255,))
    d.polygon([(470, 560), (860, 560), (790, 640), (540, 640)],
              fill=(170, 176, 188, 255), outline=OUTL + (255,), width=7)
    d.line([665, 640, 665, 700], fill=OUTL + (255,), width=8)
    # cat supervises from the counter edge (existing drawn cat)
    draw_cat(ImageDraw.Draw(frame), 905, 1415, 430, u * 3,
             eye_open=1 if reveal else 0)
    return frame

def _ledger_insert(u):
    frame = Image.new("RGBA", (W, H), (122, 82, 48, 255))
    d = ImageDraw.Draw(frame)
    for i in range(6):
        d.line([0, i * 340 + 40, W, i * 340 + 40],
               fill=(100, 66, 38, 255), width=6)
    # open ledger: two pages, ruled rows, amounts (no fake handwriting text)
    d.rounded_rectangle([90, 520, 990, 1400], radius=30,
                        fill=(64, 96, 140, 255), outline=OUTL + (255,), width=9)
    d.rounded_rectangle([125, 555, 530, 1365], radius=18,
                        fill=(250, 246, 232, 255), outline=OUTL + (255,), width=5)
    d.rounded_rectangle([550, 555, 955, 1365], radius=18,
                        fill=(246, 240, 222, 255), outline=OUTL + (255,), width=5)
    rng = np.random.default_rng(5)
    for page_x in (160, 585):
        for r in range(8):
            y = 660 + r * 86
            d.line([page_x, y, page_x + 330, y],
                   fill=(170, 180, 200, 255), width=4)
            if r < 6:  # scribble rows + amount ticks
                x = page_x + 190
                for s in range(4):
                    d.line([x + s * 34, y - 26 + rng.uniform(-4, 4),
                            x + s * 34 + 24, y - 26 + rng.uniform(-4, 4)],
                           fill=(60, 60, 90, 255), width=6)
                d.line([page_x + 20, y - 26, page_x + 90, y - 26],
                       fill=(150, 60, 50, 255), width=7)
    # Hassan's pencil crosses the last amount and writes a smaller one
    px = 300 + EP.ease(EP.clamp01(u * 1.4)) * 260
    py = 1130
    d.line([250, py + 18, 250 + EP.ease(EP.clamp01(u * 1.4)) * 300, py - 30],
           fill=(190, 50, 40, 255), width=9)
    d.polygon([(px, py), (px + 150, py - 190), (px + 195, py - 155),
               (px + 45, py + 35)], fill=(240, 180, 50, 255),
              outline=OUTL + (255,), width=6)
    d.polygon([(px, py), (px + 45, py + 35), (px + 18, py - 28)],
               fill=(250, 230, 200, 255), outline=OUTL + (255,), width=4)
    return frame

_orig_insert = EP.insert_frame
def insert_frame(action, u, t):
    if action == "scale_plant":
        return _scale_insert(u, reveal=False)
    if action == "scale_reveal":
        return _scale_insert(u, reveal=True)
    if action == "ledger_write":
        return _ledger_insert(u)
    return _orig_insert(action, u, t)
EP.insert_frame = insert_frame

# ---- beats: complete story, all four leads necessary ----
EP3 = [
 # cold open: the plant (notebook under the scale, "باش ما يضيعش")
 B("e01", action="scale_plant", caption=TXT["e01"], gap=0.35,
   sfx=[(0.9, "drawer_thud")]),
 B("e02", shot="street_wide", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=415, walk_from=60), "hassan": dict(x=860, crate=True)}),
 B("e03", shot="hanout_med", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=415), "hassan": dict(x=840, crate=True)}),
 B("e04", shot="hanout_low", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=425), "hassan": dict(x=830)}),
 B("e05", shot="hanout_med", stage="street", cast=("amin", "hassan"), gap=0.7,
   sfx=[(0.2, "keys_rattle")],
   pose={"amin": dict(x=415), "hassan": dict(x=840, gesture="pocket_pat")}),
 B("e06", shot="door_med", cast=("amin", "souad", "hassan"),
   pose={"amin": dict(x=300), "souad": dict(x=640, walk_from=1150, bag=True),
         "hassan": dict(x=950)}),
 B("e07", shot="street_wide", stage="street", cast=("amin", "souad", "hassan"),
   pose={"amin": dict(x=300), "souad": dict(x=580, bag_down=True),
         "hassan": dict(x=880)}),
 B("e08", shot="hanout_med", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=425), "hassan": dict(x=830)}),
 B("e09", shot="hanout_low", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=425), "hassan": dict(x=830)}),
 B("e10", shot="door_close", cast=("amin", "souad"), gap=0.8,
   pose={"amin": dict(x=415), "souad": dict(x=720, bag_down=True)}),
 B("e11", shot="street_wide", stage="street", cast=("amin", "souad", "hassan"),
   pose={"amin": dict(x=290), "souad": dict(x=570, bag_down=True, notebook=True),
         "hassan": dict(x=880)}),
 B("e12", shot="bakery_med", stage="street", cast=("amin", "souad", "taher"),
   pose={"amin": dict(x=280), "souad": dict(x=520, bag_down=True),
         "taher": dict(x=830, walk_from=1150, env=True, notebook=True)}),
 B("e13", shot="hanout_med", stage="street", cast=("hassan", "taher"),
   pose={"hassan": dict(x=400, flip=False), "taher": dict(x=830, env=True)}),
 B("e14", shot="door_ots", cast=("taher", "hassan"), gap=0.5,
   pose={"hassan": dict(x=330, flip=False), "taher": dict(x=760, env=True)}),
 # the audit
 B("e15", shot="street_wide", stage="street",
   cast=("amin", "souad", "hassan", "taher"),
   pose={"amin": dict(x=240), "souad": dict(x=470, bag_down=True, notebook=True),
         "hassan": dict(x=940), "taher": dict(x=710, notebook=True)}),
 B("e16", shot="door_close", cast=("amin", "souad"), gap=0.9, action="push_in",
   pose={"amin": dict(x=425), "souad": dict(x=730, bag_down=True)}),
 B("e17", shot="hanout_med", stage="street", cast=("amin", "hassan"),
   gap=0.6, sfx=[(0.3, "tea_clink")],
   pose={"amin": dict(x=425), "hassan": dict(x=820, tea=True)}),
 # payoff: under the scale all along
 B("e18", shot="hanout_low", stage="street", cast=("souad", "hassan", "amin"),
   pose={"amin": dict(x=270), "souad": dict(x=540, bag_down=True),
         "hassan": dict(x=880)}),
 B(dur=2.2, action="scale_reveal", sfx=[(0.5, "pop"), (1.4, "cat_meow")],
   gap=0.1),
 B("e19", shot="hanout_med", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=415), "hassan": dict(x=830, notebook=True)}),
 B("e20", shot="door_close", cast=("amin", "souad"),
   pose={"amin": dict(x=425), "souad": dict(x=730, bag_down=True)}),
 B(dur=2.4, action="ledger_write", sfx=[(0.4, "mail_slide")], gap=0.1),
 B("e21", shot="hanout_med", stage="street", cast=("amin", "hassan"),
   pose={"amin": dict(x=415), "hassan": dict(x=830, notebook=True)}),
 B("e22", shot="cafe_med", stage="street",
   cast=("amin", "souad", "hassan", "taher"), gap=1.2,
   sfx=[(0.4, "tea_clink"), (2.2, "cat_meow")],
   pose={"amin": dict(x=270, tea=True), "souad": dict(x=500, bag_down=True),
         "hassan": dict(x=880, tea=True), "taher": dict(x=700, notebook=True)}),
]

# ---- voices: same temporary modular stems contract as EP2 ----
def voices():
    from concurrent.futures import ThreadPoolExecutor
    def one(line):
        lid, spk, text, *_ = line
        dst = VOICE / f"{lid}-{spk}.mp3"
        if dst.exists() and dst.stat().st_size > 2000:
            return f"skip {dst.name}"
        vid, speed, _ = VOICES[spk]
        r = subprocess.run([os.environ.get("HOUMA_TTS_BIN", "/opt/hatch/bin/tts"), "speak", "--voice", vid,
                            "--language", "ar", "--speed", str(speed),
                            "--text", text, "--output", str(dst)],
                           capture_output=True, text=True, timeout=180)
        return (f"ok {dst.name} {dst.stat().st_size}" if r.returncode == 0
                and dst.exists() else f"FAIL {dst.name}: {r.stderr[-200:]}")
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for msg in ex.map(one, LINES):
            print(msg, flush=True)
    print(f"voices_wall_s={time.time()-t0:.1f}")

def assemble(segs):
    segdir = OUT / "seg-ep3"; segdir.mkdir(exist_ok=True)
    concat = segdir / "concat.txt"
    concat.write_text("".join(f"file '{Path(x).resolve()}'\n" for x in segs))
    silent = OUT / "ep3-silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-c", "copy", str(silent)], check=True)
    raw = OUT / "ep3-audio.raw"
    total = EP.build_audio(EP3, raw)
    master = OUT / "ep3-1080x1920.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent),
                    "-f", "s16le", "-ar", "48000", "-ac", "2", "-i", str(raw),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-shortest", str(master)], check=True)
    light = OUT / "ep3-720x1280.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master),
                    "-vf", "scale=720:1280", "-c:v", "libx264", "-preset",
                    "veryfast", "-crf", "24", "-c:a", "aac", "-b:a", "96k",
                    str(light)], check=True)
    EP.write_srt(EP3, OUT / "ep3.srt")
    print(f"assembled total={total:.1f}s master={master} light={light}")

def big_text(frame, text, y=240, size=150, color=(255, 214, 64)):
    d = ImageDraw.Draw(frame)
    font = ImageFont.truetype(FONT, size)
    for dx, dy in [(6, 6), (-6, 6), (6, -6), (-6, -6), (0, 8), (0, -8)]:
        d.text((W/2+dx, y+dy), text, font=font, fill=(30, 18, 10, 255),
               anchor="mm", direction="rtl", language="ar")
    d.text((W/2, y), text, font=font, fill=color + (255,),
           anchor="mm", direction="rtl", language="ar")

def thumb():
    frame, view = camera_frame("01-street-hanout-wide-morning.webp",
                               (576, 1180, 1.05))
    sc = plate_scale(view)
    def P(x, y): return plate_to_frame((x, y), view)
    amin = Char("amin", *P(405, 1700), 700*sc)
    amin.expr = "shocked"; amin.mouth_expr = "shocked"
    amin.speaking = True; amin.mouth_open = 0.85
    amin.hand_target["left"] = (amin.x-0.36*amin.h, amin.ground-0.88*amin.h)
    amin.hand_target["right"] = (amin.x+0.36*amin.h, amin.ground-0.88*amin.h)
    hassan = Char("hassan", *P(705, 1720), 760*sc)
    hassan.expr = "shocked"; hassan.mouth_expr = "shocked"
    hassan.speaking = True; hassan.mouth_open = 0.7
    hassan.hand_target["left"] = (hassan.x-0.34*hassan.h, hassan.ground-0.80*hassan.h)
    hassan.hand_target["right"] = (hassan.x+0.34*hassan.h, hassan.ground-0.80*hassan.h)
    souad = Char("souad", *P(920, 1700), 680*sc, flip=True)
    souad.expr = "suspicious"; souad.head_turn = -0.8
    taher = Char("taher", *P(215, 1640), 610*sc)
    taher.expr = "neutral"
    for c in (taher, souad, amin, hassan):
        c.draw(frame)
    # the missing notebook, huge, between Amin and Hassan
    draw_notebook(ImageDraw.Draw(frame), 555, 720, 850)
    d = ImageDraw.Draw(frame)
    d.ellipse([415, 560, 695, 880], outline=(220, 40, 40, 255), width=16)
    big_text(frame, "الدفتر ضاع!", y=235, size=160)
    frame.convert("RGB").save(OUT / "thumbnail-ep3-1080x1920.jpg", quality=92)
    frame.convert("RGB").resize((270, 480)).save(
        OUT / "thumbnail-ep3-mobile.jpg", quality=90)
    print("thumbnail done")

def stills(times):
    tl, total = EP.timeline(EP3)
    for t in times:
        fr = EP.render_frame(tl, float(t))
        fr.convert("RGB").save(HERE / "stills" / f"ep3-{float(t):06.1f}.jpg",
                               quality=90)
        print("still", t)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "timing"
    t0 = time.time()
    if mode == "voices":
        voices()
    elif mode == "timing":
        tl, total = EP.timeline(EP3)
        print(f"ep3 {total:.1f}s {len(EP3)} beats {int(total*FPS)} frames")
        for a, b, beat in tl:
            print(f"  {a:6.1f}-{b:6.1f} {beat['line'] or beat['action']}")
    elif mode == "chunk":
        seg = Path(sys.argv[4]); seg.parent.mkdir(parents=True, exist_ok=True)
        EP._render_chunk((EP3, int(sys.argv[2]), int(sys.argv[3]), str(seg)))
        print(f"chunk {sys.argv[2]}-{sys.argv[3]} wall_s={time.time()-t0:.1f}")
    elif mode == "assemble":
        assemble(sys.argv[2:])
        print(f"assemble wall_s={time.time()-t0:.1f}")
    elif mode == "thumb":
        thumb()
    elif mode == "stills":
        stills(sys.argv[2:])
