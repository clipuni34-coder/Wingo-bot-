#!/usr/bin/env python3
# build_28m.py — NoContext "Nobody expected this speech from Speed" cut (V2 fixes:
# section-B y mapping, watermark-safe strip crop, tail words, caption coverage).
import os, subprocess, glob
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(ROOT)
FF = os.path.join(os.path.dirname(BASE), "tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg")
FDIR = os.path.join(os.path.dirname(BASE), "fonts")
OUT = os.path.join(ROOT, "NoContext-SPEECH-TIKTOK-CUT-V2.mp4")
REF = os.path.join(ROOT, "REFERENCE.mp4")
TW, TH, FPS = 720, 960, 30
SPLIT = 46.9

import importlib.util
spec = importlib.util.spec_from_file_location("s28", os.path.join(ROOT, "segs_auto.py"))
SEGS = importlib.util.module_from_spec(spec); spec.loader.exec_module(SEGS)
SEGS = SEGS.SEGS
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

Y, G, R, W, BL = (255, 213, 40), (60, 220, 90), (235, 55, 60), (255, 255, 255), (80, 150, 255)
DK = (18, 18, 18)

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
      (43.1,"YOU"),(44.3,"DON'T"),(45.9,"YOU"),(46.2,"GOOD"),(46.5,"VOICE")]
AW_END = 46.85

# section B: (t0, t1, parts, y_SRC) — source-frame y; converted per punch crop at draw time
BW = [
    (47.35, 48.28, [("LIONEL ", W), ("MESSI", G)], 482, 66),
    (48.32, 51.28, [("RETIRES ", R), ("FROM", G)], 482, 66),
    (49.52, 51.28, [("INTERNATIONAL FOOTBALL", G)], 534, 46),
    (51.35, 52.95, [("GETS ANNOYED ", G), ("AF", R)], 482, 66),
    (53.05, 56.45, [("WHY IS HE ", W), ("RETIRING?", R)], 482, 66),
    (56.50, 58.65, [("38 IS COOL ", G), ("BRO", R)], 482, 66),
    (58.70, 60.75, [("FEELS ", G), ("BAD", R)], 482, 66),
    (60.80, 62.95, [("NOBODY ON", Y)], 482, 66),
    (63.00, 64.15, [("MY", R)], 581, 66),
    (64.20, 65.15, [("NOT TO HATE ANYBODY", G)], 706, 66),
    (65.15, 66.45, [("\"HATE\"", R)], 576, 66),
    (66.50, 68.95, [("I DON'T EVEN HATE", G)], 464, 46),
    (66.55, 68.95, [("MESSI!", BL)], 504, 46),
    (69.00, 71.45, [("MESSI SCORE 2", G)], 646, 66),
    (71.50, 73.95, [("BUT HE ", G), ("PLAYED", R)], 646, 66),
    (74.00, 75.95, [("HE SCORED 2", G)], 520, 66),
    (76.00, 77.25, [("THAT ", R), ("WAS", G)], 486, 66),
    (77.30, 78.25, [("THAT'S ", R), ("GONNA GET", W)], 468, 66),
    (78.30, 79.05, [("*LAUGHS*", Y)], 484, 66),
    (79.10, 79.75, [("AWW", Y)], 484, 66),
    (79.80, 81.45, [("LOOK AT ", R), ("MESSI BRO", W)], 480, 66),
    (81.50, 84.55, [("MESSI IS ", W), ("CRYING", R)], 480, 66),
    (85.90, 87.25, [("GETS ", R), ("EMOTIONAL*", W)], 484, 66),
    (87.30, 89.35, [("'HE NEVER HATED ", G), ("MESSI'", Y)], 581, 46),
]

def pop_scale(age):
    u = min(1.0, max(0.0, age / 0.22))
    if u <= 0.55:
        e = u / 0.55; sc = 0.45 + 0.67 * e * (2.0 - e)
    else:
        e = (u - 0.55) / 0.45; sc = 1.12 - 0.12 * e * (2.0 - e)
    return sc, min(1.0, 0.5 + 4.0 * u), (1.0 - u) * 4

def draw_parts(img, parts, y_top, size, t, t0, outline=DK, stroke=7, shadow=True, stretch=1.0):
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
        if shadow:
            d.text((x + 4, y + 4), txt, font=f, fill=(0, 0, 0, int(170 * al)),
                   stroke_width=stroke, stroke_fill=(0, 0, 0, int(170 * al)))
        d.text((x, y), txt, font=f, fill=col + (int(255 * al),),
               stroke_width=stroke, stroke_fill=outline + (int(255 * al),))
        x += wd
    if stretch != 1.0:
        bb = layer.getbbox()
        if bb:
            crop = layer.crop(bb)
            w2 = int(crop.size[0] * stretch)
            crop = crop.resize((w2, crop.size[1]))
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            layer.alpha_composite(crop, ((TW - w2) // 2, bb[1]))
    img.alpha_composite(layer)

def draw_title(img):
    f = ImageFont.truetype(DJ, 36)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    l1 = "\"Nobody expected this speech"
    l2a, l2b = "from ", "Speed\""
    w1 = d.textbbox((0, 0), l1, font=f)[2]
    w2 = d.textbbox((0, 0), l2a + l2b, font=f)[2]
    d.text(((TW - w1) // 2, 128), l1, font=f, fill=(18, 18, 18))
    x1 = (TW - w2) // 2
    d.text((x1, 172), l2a, font=f, fill=(18, 18, 18))
    w2a = d.textbbox((0, 0), l2a, font=f)[2]
    d.text((x1 + w2a, 172), l2b, font=f, fill=(225, 40, 45))
    img.alpha_composite(layer)

def brand_pill(img):
    f = ImageFont.truetype(LG, 22)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 795, 250, 885], radius=10, fill=(15, 15, 15, 235))
    d.text((16, 822), "NOCONTEXT", font=f, fill=(255, 255, 255, 255))
    img.alpha_composite(layer)

def brandbar(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 912, TW, 960], fill=(15, 15, 15))
    f = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), 22)
    txt = "N O C O N T E X T"
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((TW - bb[2]) // 2, 924), txt, font=f, fill=(255, 255, 255))
    d.rectangle([0, 956, TW, 960], fill=(255, 255, 255))

tmp = os.path.join(ROOT, "tmp28"); os.makedirs(tmp, exist_ok=True)
for f in glob.glob(tmp + "/*.png"):
    os.remove(f)
punchA = ["576:425:0:270", "540:399:18:283"]   # watermark-safe strip crops
punchB = ["576:768:0:66", "540:720:18:90"]
idx = 0
for si, (t0, t1, src, araw, mode, araw2) in enumerate(SEGS):
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    if t0 < SPLIT:
        base = punchA[si % 2]
        vf = f"crop={base},scale=720:534,format=rgb24"
    else:
        base = punchB[si % 2]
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
                    draw_parts(canvas, [(wd, Y)], 800, 58, t, pop, stroke=5)
        else:
            canvas = Image.open(p).convert("RGBA")
            cy, ck = (66, 1.25) if si % 2 == 0 else (90, 960 / 720.0)
            if t <= 63.0:  # our NOCONTEXT tag covers the original's same-named tag
                draw_parts(canvas, [("NOCONTEXT", W)], (442 - cy) * ck, 34, t, 47.35, stroke=4)
            for (t0b, t1b, parts, ys, sz) in BW:
                if t0b - 0.02 <= t <= t1b:
                    draw_parts(canvas, parts, (ys - cy) * ck, sz, t, t0b, stroke=7, shadow=False, stretch=1.3)
            if not (64.2 <= t <= 65.15):  # caption itself covers the watermark zone here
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
