#!/usr/bin/env python3
# build_27m.py — NoContext 27M-subs cut (flinzz-style rebuild).
# Video: reference timeline re-cut 1:1 with on-beat zoom punches, our own
# word captions + live sub counter + title box + brandbar (pop animation).
# Audio: the reference's own track (1:1 continuous — no splices).
import os, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))          # production/rightperson/next27
BASE = os.path.dirname(ROOT)                               # production/rightperson
FF = os.path.join(os.path.dirname(BASE), "tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg")
FDIR = os.path.join(os.path.dirname(BASE), "fonts")
FONT = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), 36)
OUT = os.path.join(ROOT, "NoContext-27M-TIKTOK-CUT-V1.mp4")
REF = os.path.join(ROOT, "REFERENCE.mp4")

import importlib.util
spec = importlib.util.spec_from_file_location("s27", os.path.join(ROOT, "segs_auto.py"))
SEGS = importlib.util.module_from_spec(spec); spec.loader.exec_module(SEGS)
SEGS = SEGS.SEGS

TW, TH, FPS = 720, 960, 30
# word captions: (pop_t, word, size) — words match the speech at original times
WORDS = [
    (0.8, "oh", 50), (2.0, "guys", 56), (2.4, "please", 60), (2.8, "sub", 52),
    (3.4, "man", 52), (4.5, "please", 60), (5.0, "resub", 58), (5.5, "bro", 52),
    (6.8, "everybody", 64), (7.3, "resub", 58), (7.8, "right", 56), (8.5, "I", 50),
    (9.4, "you", 52), (9.8, "in", 50), (10.3, "right", 56), (11.3, "everybody", 64),
    (11.8, "resub", 58), (14.0, "everybody", 64), (14.5, "resub", 58),
    (16.9, "goddamn", 66), (17.8, "I", 50), (20.0, "y'all", 56), (21.2, "bro", 52),
    (21.6, "thank", 58), (22.1, "here", 56), (23.6, "starting", 62), (24.9, "let's", 56),
    (25.5, "yep", 52), (26.5, "chat", 54), (29.1, "it", 50), (31.9, "about", 58),
    (32.3, "it", 50), (38.7, "thank", 58), (39.4, "Poland", 62), (40.3, "Romania", 66),
    (45.7, "27 million", 84), (57.2, "shit", 52), (58.9, "my", 52), (59.5, "f*cking", 62),
    (59.9, "speed", 60), (61.4, "Europe", 62), (62.1, "we", 50), (62.6, "f*cking", 62),
    (63.0, "stop", 56), (64.8, "tomorrow", 64),
]
WORD_Y = 772
TITLE = "speed broke his camera after hitting 27 million subs"
# counter samples (t, subs) from the original
CSAMP = [(0, 26990117), (2, 26990122), (4, 26990127), (6, 26990553), (7, 26990769),
         (8, 26990979), (9, 26991163), (10, 26991406), (11, 26991592), (12, 26991832),
         (14, 26992258), (16, 26993063), (30, 26998397), (38, 27000482), (46, 27001430),
         (55, 27001450), (63, 27001645), (67.1, 27001660)]
STK = (0, 0, 0, 235)

def counter_at(t):
    for (t0, v0), (t1, v1) in zip(CSAMP[:-1], CSAMP[1:]):
        if t <= t1:
            if t1 == t0: return v0
            return int(v0 + (v1 - v0) * (t - t0) / (t1 - t0))
    return CSAMP[-1][1]

def txt_size(d, s, f):
    bb = d.textbbox((0, 0), s, font=f, stroke_width=3)
    return bb[2] - bb[0], bb[3] - bb[1]

def wrap(words, limit=21):
    out, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > limit:
            out.append(" ".join(cur)); cur = [w]
        else:
            cur.append(w)
    if cur: out.append(" ".join(cur))
    return out

def pop_scale(age):
    u = min(1.0, max(0.0, age / 0.22))
    if u <= 0.55:
        e = u / 0.55
        sc = 0.45 + 0.67 * e * (2.0 - e)
    else:
        e = (u - 0.55) / 0.45
        sc = 1.12 - 0.12 * e * (2.0 - e)
    al = min(1.0, 0.5 + 4.0 * u)
    return sc, al, (1.0 - u) * 4

def draw_word(img, word, y_top, size, t, t0):
    """One caption word with the pop animation, centered at fixed y."""
    age = t - t0
    if age < -0.02:
        return
    sc, al, rise = pop_scale(age)
    f = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), max(8, int(size * sc)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = txt_size(d, word, f)
    x = (TW - w) // 2 - 6
    y = y_top - rise
    d.text((x + 3, y + 3), word, font=f, fill=(0, 0, 0, int(200 * al)), stroke_width=3, stroke_fill=(0, 0, 0, int(200 * al)))
    d.text((x, y), word, font=f, fill=(255, 255, 255, int(255 * al)), stroke_width=3, stroke_fill=(10, 10, 10, int(255 * al)))
    img.alpha_composite(layer)

def box_text(img, text, y_top, size, cx=TW // 2, pad=18, alpha=1.0):
    """White rounded box + dark text (title + counter, matching the original)."""
    f = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), size)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = txt_size(d, text, f)
    x0, y0 = cx - w // 2 - pad, y_top - pad // 2
    x1, y1 = cx + w // 2 + pad, y_top + h + pad
    d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(255, 255, 255, int(255 * alpha)))
    d.text((cx - w // 2 - 3, y_top - 3), text, font=f, fill=(12, 12, 12, int(255 * alpha)), stroke_width=1, stroke_fill=(12, 12, 12, int(255 * alpha)))
    img.alpha_composite(layer)

# ---------- render video frames ----------
tmp = os.path.join(ROOT, "tmp27"); os.makedirs(tmp, exist_ok=True)
for f in glob.glob(tmp + "/*.png"):
    os.remove(f)
idx = 0
punches = ["576:768:0:0", "512:683:32:43"]     # on-beat zoom-punch crops
words_end = []
for i, (pop, w, sz) in enumerate(WORDS):
    nxt = WORDS[i + 1][0] if i + 1 < len(WORDS) else 66.7
    words_end.append(nxt - 0.02)  # zero overlap: word vanishes just before the next pops

for si, (t0, t1, src, araw, mode, araw2) in enumerate(SEGS):
    dur = t1 - t0
    crop = "491:655:42:165" if t0 < 6.9 else punches[si % 2]
    vf = (f"crop={crop},scale={TW}:{TH},fps={FPS},format=rgb24,"
          "scale=flags=lanczos")
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    cmd = [FF, "-y", "-v", "error", "-ss", f"{araw2:.4f}", "-i", REF,
           "-frames:v", str(n1 - n0), "-vf", vf, "-start_number", str(n0),
           os.path.join(tmp, "f_%06d.png")]
    subprocess.run(cmd, check=True)
    for n in range(n0, n1):
        p = os.path.join(tmp, f"f_{n:06d}.png")
        if not os.path.exists(p):
            continue
        img = Image.open(p).convert("RGBA")
        t = n / FPS
        if t < 6.95:  # title box (intro)
            box_text(img, wrap(TITLE.split())[0], 96, 40) if False else None
            for li, line in enumerate(wrap(TITLE.split())):
                pass
            # draw the 3 wrapped title lines as one stacked box block
            f40 = ImageFont.truetype(os.path.join(FDIR, "Anton.ttf"), 40)
            lines = wrap(TITLE.split())
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            dd = ImageDraw.Draw(layer)
            maxw = max(txt_size(dd, ln, f40)[0] for ln in lines)
            x0, y0 = 44, 60
            x1, y1 = 44 + maxw + 36, 60 + len(lines) * 48 + 18
            dd.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(255, 255, 255, 255))
            for li, ln in enumerate(lines):
                dd.text((x0 + 18, 68 + li * 48), ln, font=f40, fill=(12, 12, 12), stroke_width=1, stroke_fill=(12, 12, 12))
            img.alpha_composite(layer)
        for (pop, w, sz), tend in zip(WORDS, words_end):
            if pop - 0.02 <= t <= tend:
                draw_word(img, w, WORD_Y, sz, t, pop)
        box_text(img, f"{counter_at(t):,}", 836, 40)
        img.convert("RGB").save(p)
        idx += 1
print(f"frames rendered {idx}")

# ---------- audio: the reference's own track (continuous 1:1) ----------
wav = os.path.join(ROOT, "aud27.wav")
subprocess.run([FF, "-y", "-v", "error", "-i", REF, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)

# ---------- mux ----------
cmd = [FF, "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "0",
       "-i", os.path.join(tmp, "f_%06d.png"), "-i", wav,
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
subprocess.run([FF.replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries",
                "format=duration", "-of", "default=nw=1", OUT], check=True)
print("OUT", OUT, os.path.getsize(OUT))
