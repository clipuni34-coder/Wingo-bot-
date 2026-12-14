#!/usr/bin/env python3
# build_28m.py — NoContext "Nobody expected this speech from Speed" cut.
# Sections: A (0-46.9) white layout + strip + yellow speech words; B (47+) full-bleed + phrase captions.
# Video: reference timeline 1:1 with on-beat zoom punches. Audio: reference's own track.
import os, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(ROOT)
FF = os.path.join(os.path.dirname(BASE), "tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg")
FDIR = os.path.join(os.path.dirname(BASE), "fonts")
OUT = os.path.join(ROOT, "NoContext-SPEECH-TIKTOK-CUT-V1.mp4")
REF = os.path.join(ROOT, "REFERENCE.mp4")
TW, TH, FPS = 720, 960, 30
SPLIT = 46.9

import importlib.util
spec = importlib.util.spec_from_file_location("s28", os.path.join(ROOT, "segs_auto.py"))
SEGS = importlib.util.module_from_spec(spec); spec.loader.exec_module(SEGS)
SEGS = SEGS.SEGS
# split any seg that crosses the section boundary (1:1 offsets)
_norm = []
for (a, b, sc, vr, ac, ar) in SEGS:
    if a < SPLIT < b:
        _norm.append((a, SPLIT, sc, a, ac, a))
        _norm.append((SPLIT, b, sc, SPLIT, ac, SPLIT))
    else:
        _norm.append((a, b, sc, a, ac, a))
SEGS = _norm

LG = os.path.join(FDIR, "LuckiestGuy-Regular.ttf")
DJ = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
if not os.path.exists(DJ):
    DJ = os.path.join(FDIR, "Anton.ttf")

Y, G, R, W, BL, PK = (255, 213, 40), (60, 220, 90), (235, 55, 60), (255, 255, 255), (80, 150, 255), (240, 110, 180)
DK = (18, 18, 18)

# section A: (pop, word) — word-by-word speech captions (yellow)
AW = [(0.0,"HOW"),(0.8,"ARE"),(2.4,"I'M"),(3.0,"25"),(4.0,"YEARS"),(4.4,"OLD"),(5.9,"YES"),
      (7.2,"ARE"),(7.8,"YOU"),(10.6,"10"),(11.0,"YEARS"),(11.7,"RIGHT"),(12.9,"KNOW"),
      (13.5,"MAYBE"),(14.2,"EVERYBODY"),(14.9,"SAY"),(15.6,"MY"),(16.1,"VOICE"),(16.5,"IS"),
      (17.0,"YOUNG"),(17.6,"PEOPLE JUST"),(18.0,"LAUGH"),(18.5,"ME"),(19.2,"LAUGH"),(19.7,"YOU"),
      (20.1,"LISTEN"),(20.8,"SEE"),(21.2,"THIS"),(21.7,"HONEY"),(22.1,"GOTTA"),(22.9,"THAT"),
      (23.4,"PEOPLE"),(23.8,"LAUGH"),(24.2,"AT"),(24.6,"TALK"),(25.1,"YOU"),(25.5,"HATEFUL"),
      (25.9,"TOWARDS"),(26.4,"THAT'S"),(26.8,"LIFE"),(27.5,"AS"),(27.9,"A"),(28.4,"AS"),
      (29.4,"PART"),(30.0,"IT'S"),(30.5,"PEOPLE"),(30.9,"LIKE"),(31.4,"SO"),(31.8,"HAVE"),
      (32.4,"STRONG"),(32.9,"BE"),(33.4,"AT"),(33.9,"DAY"),(34.3,"PEOPLE"),(34.8,"YOU"),
      (35.4,"TIME"),(35.8,"MATTER"),(36.2,"THE"),(36.6,"WORLD"),(37.1,"PERFECT"),(37.6,"THE"),
      (38.0,"PEOPLE"),(38.4,"HATE"),(39.2,"WHAT"),(40.7,"YOU"),(41.1,"NICE"),(42.5,"I"),
      (43.1,"YOU"),(44.3,"DON'T"),(45.9,"YOU")]
AW_END = 46.85

# section B: (t0, t1, parts[(text,color)], y, size)
BW = [
    (47.35, 48.28, [("LIONEL ", W), ("MESSI", G)], 470, 46),
    (48.32, 51.28, [("RETIRES ", R), ("FROM", G)], 470, 46),
    (49.52, 51.28, [("INTERNATIONAL FOOTBALL", G)], 516, 46),
    (51.35, 52.95, [("GETS ANNOYED ", G), ("AF", R)], 478, 46),
    (53.05, 56.45, [("WHY IS HE ", W), ("RETIRING?", R)], 478, 46),
    (56.50, 58.65, [("38 IS COOL ", G), ("BRO", R)], 478, 46),
    (58.70, 60.75, [("FEELS ", G), ("BAD", R)], 478, 46),
    (60.80, 62.95, [("NOBODY ON", Y)], 478, 46),
    (63.00, 64.15, [("MY", R)], 556, 42),
    (64.20, 66.45, [("NOT TO HATE ANYBODY", G)], 678, 46),
    (66.50, 68.95, [("I DON'T EVEN HATE ", G), ("MESSI!", BL)], 592, 46),
    (69.00, 71.45, [("MESSI SCORE 2", G)], 620, 46),
    (71.50, 73.95, [("BUT HE ", G), ("PLAYED", R)], 620, 46),
    (74.00, 75.95, [("HE SCORED 2", G)], 504, 46),
    (76.00, 77.25, [("THAT ", R), ("WAS", G)], 470, 46),
    (77.30, 78.25, [("THAT'S ", R), ("GONNA GET", W)], 612, 46),
    (78.30, 79.05, [("*LAUGHS*", Y)], 456, 42),
    (79.10, 79.75, [("AWW", Y)], 456, 42),
    (79.80, 81.45, [("LOOK AT ", R), ("MESSI BRO", W)], 486, 46),
    (81.50, 84.55, [("MESSI IS ", W), ("CRYING", R)], 486, 46),
    (85.90, 87.25, [("GETS ", R), ("EMOTIONAL*", W)], 456, 46),
    (87.30, 89.35, [("'HE NEVER HATED ", G), ("MESSI'", Y)], 592, 46),
]

def pop_scale(age):
    u = min(1.0, max(0.0, age / 0.22))
    if u <= 0.55:
        e = u / 0.55; sc = 0.45 + 0.67 * e * (2.0 - e)
    else:
        e = (u - 0.55) / 0.45; sc = 1.12 - 0.12 * e * (2.0 - e)
    return sc, min(1.0, 0.5 + 4.0 * u), (1.0 - u) * 4

def draw_parts(img, parts, y_top, size, t, t0, outline=DK, stroke=5):
    """Multi-color caption parts on one line, centered, with pop animation."""
    age = t - t0
    if age < -0.02:
        return
    sc, al, rise = pop_scale(age)
    f = ImageFont.truetype(LG, max(8, int(size * sc)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    widths = []
    for txt, _ in parts:
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        widths.append(bb[2] - bb[0])
    total = sum(widths)
    x = (TW - total) // 2
    y = y_top - rise
    for (txt, col), wd in zip(parts, widths):
        d.text((x + 3, y + 3), txt, font=f, fill=(0, 0, 0, int(170 * al)),
               stroke_width=stroke, stroke_fill=(0, 0, 0, int(170 * al)))
        d.text((x, y), txt, font=f, fill=col + (int(255 * al),),
               stroke_width=stroke, stroke_fill=outline + (int(255 * al),))
        x += wd
    img.alpha_composite(layer)

def draw_title(img):
    f = ImageFont.truetype(DJ, 36)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    l1 = "\"Nobody expected this speech"
    l2a, l2b = "from ", "Speed\""
    w1 = d.textbbox((0, 0), l1, font=f)[2]
    w2 = d.textbbox((0, 0), l2a + l2b, font=f)[2]
    x0 = (TW - w1) // 2
    d.text((x0, 128), l1, font=f, fill=(18, 18, 18))
    x1 = (TW - w2) // 2
    d.text((x1, 172), l2a, font=f, fill=(18, 18, 18))
    w2a = d.textbbox((0, 0), l2a, font=f)[2]
    d.text((x1 + w2a, 172), l2b, font=f, fill=(225, 40, 45))
    img.alpha_composite(layer)

def brand_pill(img):
    """Cover the source watermark (left mid) with our own small brand pill."""
    f = ImageFont.truetype(LG, 22)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([16, 578, 236, 622], radius=10, fill=(15, 15, 15, 235))
    d.text((32, 586), "NOCONTEXT", font=f, fill=(255, 255, 255, 255))
    img.alpha_composite(layer)

def brandbar(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 912, TW, 960], fill=(15, 15, 15))
    f = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), 22)
    txt = "N O C O N T E X T"
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((TW - bb[2]) // 2, 924), txt, font=f, fill=(255, 255, 255))
    d.rectangle([0, 956, TW, 960], fill=(255, 255, 255))

# ---------- render ----------
tmp = os.path.join(ROOT, "tmp28"); os.makedirs(tmp, exist_ok=True)
for f in glob.glob(tmp + "/*.png"):
    os.remove(f)
punchA = ["576:460:0:270", "540:432:18:284"]        # strip zoom-punch (section A)
punchB = ["576:768:0:66", "540:720:18:90"]          # full-bleed zoom-punch (section B)
idx = 0
for si, (t0, t1, src, araw, mode, araw2) in enumerate(SEGS):
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    # extract with the section's base crop (a seg never crosses SPLIT after beat_sync; force safe crop per seg start)
    crop = (punchA[si % 2] if t0 < SPLIT else punchB[si % 2]) if t0 >= SPLIT or t0 < SPLIT else ""
    if t0 < SPLIT:
        base = punchA[si % 2]
    else:
        base = punchB[si % 2]
    # scale crop dims to 720x960 (A: 720x575 on white; B: 720x960 full)
    if t0 < SPLIT:
        vf = f"crop={base},scale=720:575,format=rgb24"
    else:
        vf = f"crop={base},scale=720:960,format=rgb24"
    cmd = [FF, "-y", "-v", "error", "-ss", f"{araw2:.4f}", "-i", REF,
           "-frames:v", str(n1 - n0), "-vf", vf, "-start_number", str(n0),
           os.path.join(tmp, "f_%06d.png")]
    subprocess.run(cmd, check=True)
    for n in range(n0, n1):
        p = os.path.join(tmp, f"f_{n:06d}.png")
        if not os.path.exists(p):
            continue
        t = n / FPS
        if t < SPLIT:
            canvas = Image.new("RGBA", (TW, TH), (255, 255, 255, 255))
            strip = Image.open(p).convert("RGBA")
            canvas.alpha_composite(strip, (0, 222))
            draw_title(canvas)
            for i, (pop, wd) in enumerate(AW):
                nxt = AW[i + 1][0] if i + 1 < len(AW) else AW_END
                if pop - 0.02 <= t <= nxt - 0.02:
                    draw_parts(canvas, [(wd, Y)], 812, 58, t, pop, stroke=5)
        else:
            canvas = Image.open(p).convert("RGBA")
            for (t0b, t1b, parts, yy, sz) in BW:
                if t0b - 0.02 <= t <= t1b:
                    draw_parts(canvas, parts, yy, sz, t, t0b, stroke=5)
            brand_pill(canvas)
        brandbar(canvas)
        canvas.convert("RGB").save(p)
        idx += 1
print("frames", idx)

wav = os.path.join(ROOT, "aud28.wav")
subprocess.run([FF, "-y", "-v", "error", "-i", REF, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
cmd = [FF, "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "0",
       "-i", os.path.join(tmp, "f_%06d.png"), "-i", wav,
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
subprocess.run([FF.replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries",
                "format=duration", "-of", "default=nw=1", OUT], check=True)
print("OUT", OUT, os.path.getsize(OUT))
