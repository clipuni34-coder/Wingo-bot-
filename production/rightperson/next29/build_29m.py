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
DJX = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
Y, G, R, W, BL = (255, 213, 40), (60, 220, 90), (235, 55, 60), (255, 255, 255), (80, 150, 255)
DK = (18, 18, 18)

# parent takes (the reference's own shot cuts) — sub-seg nudges stay in-scene
PARENTS = [(0, 0.37), (0.37, 3.2), (3.2, 10.3), (10.3, 13.3), (13.3, 24.5), (24.5, 34.37),
           (34.37, 42.23), (42.23, 49.73), (49.73, 50.63), (50.63, 63.93)]

# word table: (pop_time, word) — read from the reference's own captions
WORDS = [
    (0.00, 0.20, "F*CKING"), (0.25, 0.70, "CONFUSED"), (0.75, 1.15, "OKAY"), (1.25, 1.45, "MY"),
    (1.50, 2.45, "SORRY"), (2.50, 2.95, "OKAY"), (3.00, 3.20, "YEAH"), (3.25, 3.45, "I'M"),
    (3.50, 3.70, "TO"), (3.75, 4.30, "BUY"),
    (9.00, 9.20, "F*CK"), (9.25, 9.45, "IS"), (9.50, 9.70, "A"), (9.75, 10.40, "DANDY"),
    (11.75, 11.95, "HOW"), (12.00, 12.20, "ARE"), (12.25, 12.55, "BRO"),
    (12.75, 12.95, "WHAT"), (13.00, 13.20, "SAID"), (13.25, 13.75, "WHAT"),
    (14.75, 15.90, "29,000"), (16.00, 16.20, "FOR"), (16.25, 17.30, "COLOGNE"),
    (18.50, 18.70, "YOU'RE"), (18.75, 18.95, "KIDDING"), (19.00, 19.40, "ME"),
    (20.50, 21.90, "29,000"), (22.00, 22.90, "USD"), (23.25, 28.95, "KOREAN"),
    (29.00, 29.20, "OKAY"), (29.25, 29.45, "OKAY"), (29.50, 29.85, "WHAT"), (29.90, 30.25, "CONVERTED"),
    (30.30, 30.50, "IN"), (30.55, 30.80, "USD"), (30.85, 31.05, "WHAT"), (31.10, 31.30, "WHAT"), (31.35, 31.75, "THAT"),
    (33.50, 35.20, "$29,000"), (35.25, 35.70, "FOR"), (35.75, 37.75, "COLOGNE"),
    (38.40, 38.65, "I"), (38.70, 38.95, "BETTER"), (39.00, 39.25, "BE"), (39.30, 39.55, "SMELLING"),
    (39.60, 39.85, "LIKE"), (39.90, 40.75, "RONALDO"), (40.80, 41.20, "BRO"),
    (41.25, 41.45, "WHAT"), (41.50, 41.70, "IS"), (41.75, 41.95, "DANTE"),
    (42.00, 42.20, "CHAT"), (42.25, 42.45, "I'M"), (42.50, 42.70, "TRYING"), (42.75, 42.95, "FIGURE"),
    (43.00, 43.20, "WHAT'S"), (43.25, 43.70, "DANTE"), (43.75, 44.25, "TOO"),
    (44.75, 45.10, "HELL"), (45.15, 45.45, "LIKE"), (45.50, 45.80, "LIKE"), (45.85, 46.15, "BRO"), (46.20, 46.45, "LIKE"),
    (46.50, 46.80, "WHAT"), (46.85, 47.10, "IS"), (47.15, 47.50, "THAT"), (47.55, 48.45, "THAT"),
    (48.50, 48.80, "KEEP"), (48.85, 49.20, "SEEING"), (49.25, 50.45, "DANDY"),
    (50.50, 50.70, "THIS"), (50.75, 50.95, "KID'S"), (51.00, 51.45, "WEIRD"),
    (54.50, 54.70, "HEY"), (54.75, 54.95, "HEY"), (55.00, 55.45, "WHAT"), (55.50, 55.70, "WHATEVER"),
    (55.75, 55.95, "THEY"), (56.00, 56.20, "THEY"), (56.25, 56.45, "OH"), (56.50, 56.70, "OH"), (56.75, 57.20, "ANYONE"),
    (57.25, 57.45, "YES"), (57.50, 57.70, "YES"), (57.75, 57.95, "THAT'S"),
    (58.00, 59.20, "YEAH"), (59.25, 59.70, "I"), (59.75, 59.95, "IT"), (60.00, 60.70, "LIKE"), (60.75, 62.40, "$2,000"),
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
    stroke = 5 if "$" in txt else max(5, int(size * 0.13))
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


def title_card(img, t):
    if t > 7.0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([48, 66, 528, 196], radius=16, fill=(255, 255, 255, 245))
    f = ImageFont.truetype(DJX, 33)
    l1, l2 = "Speed bought this kid", "cologne :O"
    b1 = d.textbbox((0, 0), l1, font=f)
    b2 = d.textbbox((0, 0), l2, font=f)
    d.text(((TW - b1[2]) // 2, 84), l1, font=f, fill=(18, 18, 18))
    d.text(((TW - b2[2]) // 2, 136), l2, font=f, fill=(18, 18, 18))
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
        for (pop, end, wd) in WORDS:
            if pop - 0.02 <= t <= end:
                draw_word(canvas, wd, 838, 64, t, pop)
        title_card(canvas, t)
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
