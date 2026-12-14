#!/usr/bin/env python3
# build_29m.py — NoContext "Speed buys kid cologne" cut (V1)
# stable native framing 576x1024, on-beat segs, word pops = speech timing,
# badge/sticker coverage, NOCONTEXT brandbar. Audio = REFERENCE's own track.
import os, subprocess, glob
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(ROOT)
FF = os.path.join(os.path.dirname(BASE), "tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg")
FDIR = os.path.join(os.path.dirname(BASE), "fonts")
OUT = os.path.join(ROOT, "NoContext-COLOGNE-TIKTOK-CUT-V1.mp4")
REF = os.path.join(ROOT, "REFERENCE.mp4")
TW, TH, FPS = 576, 1024, 30

import importlib.util
spec = importlib.util.spec_from_file_location("s29", os.path.join(ROOT, "segs_auto.py"))
SEGS = importlib.util.module_from_spec(spec); spec.loader.exec_module(SEGS)
SEGS = SEGS.SEGS

LG = os.path.join(FDIR, "LuckiestGuy-Regular.ttf")
Y, G, R, W, BL = (255, 213, 40), (60, 220, 90), (235, 55, 60), (255, 255, 255), (80, 150, 255)
DK = (18, 18, 18)

# parent takes (the reference's own shot cuts) — sub-seg nudges stay in-scene
PARENTS = [(0, 0.37), (0.37, 3.2), (3.2, 10.3), (10.3, 13.3), (13.3, 24.5), (24.5, 34.37),
           (34.37, 42.23), (42.23, 49.73), (49.73, 50.63), (50.63, 63.93)]

# word table: (pop_time, word) — read from the reference's own captions
WORDS = [
    (0.00, "F*CKING"), (0.25, "CONFUSED"), (0.75, "OKAY"), (1.25, "MY"),
    (1.50, "SORRY"), (2.50, "OKAY"), (3.00, "YEAH"), (3.25, "I'M"),
    (3.50, "TO"), (3.75, "BUY"),
    (9.00, "F*CK"), (9.25, "IS"), (9.50, "A"), (9.75, "DANDY"),
    (11.75, "HOW"), (12.00, "ARE"), (12.25, "BRO"),
    (12.75, "WHAT"), (13.00, "SAID"), (13.25, "WHAT"),
    (14.75, "29,000"), (16.00, "FOR"), (16.25, "COLOGNE"),
    (18.50, "YOU'RE"), (18.75, "KIDDING"), (19.00, "ME"),
    (20.50, "29,000"), (22.00, "USD"), (23.25, "KOREAN"),
    (29.00, "OKAY"), (29.25, "OKAY"), (29.50, "WHAT"), (29.90, "CONVERTED"),
    (30.30, "IN"), (30.55, "USD"), (30.85, "WHAT"), (31.10, "WHAT"), (31.35, "THAT"),
    (33.50, "$29,000"), (35.25, "FOR"), (35.75, "COLOGNE"),
    (37.50, "I"), (37.90, "BETTER"), (38.25, "SMELLING"), (38.55, "LIKE"), (38.85, "RONALDO"),
    (40.50, "BRO"), (41.25, "WHAT"), (41.50, "IS"), (41.75, "DANTE"),
    (42.00, "CHAT"), (42.25, "I'M"), (42.50, "TRYING"), (42.75, "FIGURE"),
    (43.00, "WHAT'S"), (43.25, "DANTE"), (43.75, "TOO"),
    (44.75, "HELL"), (45.15, "LIKE"), (45.50, "LIKE"), (45.85, "BRO"), (46.20, "LIKE"),
    (46.50, "WHAT"), (46.85, "IS"), (47.15, "THAT"), (47.55, "THAT"),
    (48.50, "KEEP"), (48.85, "SEEING"), (49.25, "DANDY"),
    (50.50, "THIS"), (50.75, "KID'S"), (51.00, "WEIRD"),
    (54.50, "HEY"), (54.75, "HEY"), (55.00, "WHAT"), (55.50, "WHATEVER"),
    (55.75, "THEY"), (56.00, "THEY"), (56.25, "OH"), (56.50, "OH"), (56.75, "ANYONE"),
    (57.25, "YES"), (57.50, "YES"), (57.75, "THAT'S"),
    (58.00, "YEAH"), (59.25, "I"), (59.75, "IT"), (60.00, "LIKE"), (60.75, "$2,000"),
]

def pop_scale(age):
    # FINAL pop: snap in small -> overshoot -> settle (V7 spec)
    u = age / 0.22
    if u >= 1.6:
        return 1.0, 1.0, 0
    if u < 1.0:
        sc = 0.45 + 0.67 * u
    else:
        v = u - 1.0
        sc = 1.12 - 0.12 * (v / 0.6)
    al = min(1.0, 0.5 + 4 * u)
    rise = 4 if u < 1.0 else 0
    return sc, al, rise

def draw_word(img, txt, y_top, size, t, t0, stretch=1.15):
    age = t - t0
    if age < -0.02:
        return
    sc, al, rise = pop_scale(age)
    f = ImageFont.truetype(LG, max(8, int(size * sc)))
    stroke = max(5, int(size * 0.13))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    wd = bb[2] - bb[0]
    x = (TW - wd) // 2
    y = y_top - rise
    d.text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, int(160 * al)),
           stroke_width=stroke, stroke_fill=(0, 0, 0, int(160 * al)))
    d.text((x, y), txt, font=f, fill=W + (int(255 * al),),
           stroke_width=stroke, stroke_fill=DK + (int(255 * al),))
    if stretch != 1.0:
        bb = layer.getbbox()
        if bb:
            crop = layer.crop(bb)
            w2 = int(crop.size[0] * stretch)
            crop = crop.resize((w2, crop.size[1]))
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            layer.alpha_composite(crop, ((TW - w2) // 2, bb[1]))
    img.alpha_composite(layer)

def brand_pill(img):
    f = ImageFont.truetype(LG, 15)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 872, 122, 936], radius=8, fill=(15, 15, 15, 235))
    d.text((10, 893), "NOCONTEXT", font=f, fill=(255, 255, 255, 255))
    img.alpha_composite(layer)

def sticker_cover(img):
    f = ImageFont.truetype(LG, 13)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([238, 782, 338, 852], radius=8, fill=(15, 15, 15, 235))
    d.text((246, 806), "NOCONTEXT", font=f, fill=(255, 255, 255, 255))
    img.alpha_composite(layer)

def brandbar(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 976, TW, 1024], fill=(15, 15, 15))
    f = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), 22)
    txt = "N O C O N T E X T"
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((TW - bb[2]) // 2, 988), txt, font=f, fill=(255, 255, 255))
    d.rectangle([0, 1020, TW, 1024], fill=(255, 255, 255))

tmp = os.path.join(ROOT, "tmp29"); os.makedirs(tmp, exist_ok=True)
for f in glob.glob(tmp + "/*.png"):
    os.remove(f)

def parent_of(t):
    for p0, p1 in PARENTS:
        if p0 - 0.05 <= t < p1 - 0.05:
            return p0, p1
    return PARENTS[-1]

idx = 0
run_i = {}
for si, (t0, t1, sc, vr, ac, ar) in enumerate(SEGS):
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    p0, p1 = parent_of(vr)
    key = p0
    run_i[key] = run_i.get(key, -1) + 1
    # on-beat visible cuts inside long takes: alternate a small forward nudge,
    # never crossing the parent take (stays in-scene), never past clip end
    nudge = 0.18 if run_i[key] % 2 == 1 else 0.0
    if vr + (t1 - t0) + nudge > p1 - 0.05 or vr + (t1 - t0) + nudge > 63.9 - 0.05:
        nudge = 0.0
    vs = vr + nudge
    vf = "format=rgb24"
    cmd = [FF, "-y", "-v", "error", "-ss", f"{vs:.4f}", "-i", REF,
           "-frames:v", str(n1 - n0), "-vf", vf, "-start_number", str(n0),
           os.path.join(tmp, "f_%06d.png")]
    subprocess.run(cmd, check=True)
    for n in range(n0, n1):
        p = os.path.join(tmp, f"f_{n:06d}.png")
        if not os.path.exists(p):
            continue
        t = n / FPS
        canvas = Image.open(p).convert("RGBA")
        for i, (pop, wd) in enumerate(WORDS):
            nxt = WORDS[i + 1][0] if i + 1 < len(WORDS) else 63.9
            if pop - 0.02 <= t <= nxt - 0.02:
                draw_word(canvas, wd, 832, 62, t, pop)
        sticker_cover(canvas)
        brand_pill(canvas)
        brandbar(canvas)
        canvas.convert("RGB").save(p)
        idx += 1
print("frames", idx)

wav = os.path.join(ROOT, "aud29.wav")
subprocess.run([FF, "-y", "-v", "error", "-i", REF, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
cmd = [FF, "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "0",
       "-i", os.path.join(tmp, "f_%06d.png"), "-i", wav,
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("OUT", OUT, os.path.getsize(OUT))
