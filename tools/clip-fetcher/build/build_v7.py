#!/usr/bin/env python3
"""RIGHT-PERSON rebuild V7 = V6 + original-style fixes from user's screenshots:
red wash at $29,000, thick outline + drop shadow text, IN=white/USD=green,
early text stacks at mid-frame (y 440/530)."""
import subprocess, os, colorsys
from PIL import Image, ImageDraw, ImageFont

BASE = "production/rightperson/rebuild"
RAW = f"{BASE}/raw"
WORK = f"{BASE}/work7"
os.makedirs(WORK, exist_ok=True)
FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
FONT = "production/fonts/Anton.ttf"
REF_DUR = 43.9256
FPS = 25

W = "#FFFFFF"; RED = "#FF2020"; PINK = "#FF2D8E"; GREEN = "#22E83B"
YEL = "#FFE94A"; YG = "#D8E82E"; BLUE = "#2E9BFF"; WAVE = "WAVE"

CROP_A = "450:600:63:335"; CROP_B = "450:600:63:320"  # B: starts below the burned title-hook box AND its black bar
SRC_A = f"{RAW}/7392304618337848608.mp4"
SRC_B = f"{RAW}/7392301222708956462.mp4"

SEGS = [
    (0.0, 1.8, SRC_A, 10.0, CROP_A), (1.8, 3.6, SRC_A, 2.0, CROP_A),
    (3.6, 4.5, SRC_B, 18.5, CROP_B), (4.5, 5.4, SRC_B, 20.0, CROP_B),
    (5.4, 6.0, SRC_B, 29.5, CROP_B), (6.0, 6.5, SRC_B, 30.0, CROP_B),
    (6.5, 7.0, SRC_B, 30.5, CROP_B), (7.0, 7.5, SRC_B, 31.0, CROP_B),
    (7.5, 8.9, SRC_B, 43.5, CROP_B), (8.9, 9.5, SRC_A, 24.0, CROP_A),
    (9.5, 10.5, SRC_A, 25.0, CROP_A), (10.5, 11.3, SRC_A, 26.5, CROP_A),
    (11.3, 13.9, SRC_B, 36.0, CROP_B), (13.9, 14.5, SRC_A, 32.5, CROP_A),
    (14.5, 15.4, SRC_A, 33.5, CROP_A), (15.4, 16.4, SRC_A, 22.0, CROP_A),
    (16.4, 17.9, SRC_A, 20.0, CROP_A), (17.9, 18.8, SRC_A, 21.0, CROP_A),
    (18.8, 20.1, SRC_A, 23.0, CROP_A), (20.1, 21.0, SRC_A, 15.5, CROP_A),
    (21.0, 22.4, SRC_A, 84.0, CROP_A), (22.4, 23.0, SRC_A, 85.5, CROP_A),
    (23.0, 25.7, SRC_A, 86.0, CROP_A), (25.7, 26.6, SRC_A, 90.0, CROP_A),
    (26.6, 30.4, SRC_A, 92.0, CROP_A), (30.4, 31.2, SRC_B, 46.5, CROP_B),
    (31.2, 32.2, SRC_B, 47.5, CROP_B), (32.2, 32.9, SRC_B, 48.0, CROP_B),
    (32.9, 34.0, SRC_B, 48.5, CROP_B), (34.0, 35.2, SRC_A, 68.0, CROP_A),
    (35.2, 36.4, SRC_A, 69.5, CROP_A), (36.4, 38.3, SRC_B, 4.5, CROP_B),
    (38.3, 40.2, SRC_A, 76.0, CROP_A), (40.2, 42.0, SRC_A, 78.0, CROP_A),
    (42.0, REF_DUR, SRC_A, 95.5, CROP_A),
]

WASHES = [
    (1.9, 3.55, (235, 40, 30, 155)),   # RED at $29,000 (user screenshot; ref keeps wash ~1.6s)
    (4.5, 4.85, (200, 230, 30, 150)), (9.0, 9.35, (255, 255, 255, 165)),
    (20.2, 20.55, (30, 220, 40, 130)), (32.2, 32.55, (200, 230, 30, 150)),
    (35.15, 35.5, (30, 220, 40, 130)), (39.95, 40.55, (30, 220, 40, 130)),
]

# (words, colors, y_top, pop_times, t_end, size, wave)  — early beats mid stacks 440/530
LINES = [
    (["$29,000"], [GREEN], 440, [1.95], 3.6, 82, False),
    (["FOR","SOME","COLOGNE"], [PINK,PINK,PINK], 440, [3.65,3.80,3.95], 4.5, 82, False),
    (["STINKY"], [PINK], 530, [3.70], 4.5, 82, False),
    (["YOU","KIDDING","ME"], [YG,YG,YG], 440, [4.55,4.65,4.75], 5.4, 82, False),
    (["29,000"], [GREEN], 440, [5.50], 6.0, 82, False),
    (["$29,000","USD?"], [GREEN,GREEN], 440, [6.06,6.30], 6.5, 82, False),
    (["NO"], [PINK], 440, [6.58], 7.0, 82, False),
    (["NO","FOR","REAL"], [PINK,PINK,PINK], 440, [7.06,7.18,7.30], 7.5, 82, False),
    (["WHAT","IS","THAT","CONVERTED"], [YEL,YEL,YEL,YEL], 440, [7.65,7.80,7.95,8.10], 8.9, 82, False),
    (["IN","USD"], [W,GREEN], 530, [8.45,8.65], 8.9, 82, False),
    (["OH"], [PINK], 440, [9.75], 10.5, 82, False),
    (["DOLLAR"], [PINK], 530, [10.0], 10.5, 82, False),
    (["'THAT'S","GOOD'"], [GREEN,GREEN], 440, [10.6,10.8], 11.3, 82, False),
    (["*ASKING","TO","BUY","FOR","HIM"], [YEL]*5, 440, [11.50,11.62,11.74,11.86,11.98], 13.9, 82, False),
    (["ONE","TOO"], [YEL,YEL], 530, [12.30,12.45], 13.9, 82, False),
    (["'SNIFF'"], [PINK], 440, [14.0], 14.5, 82, False),
    (["FUCKING","STINK"], [PINK,PINK], 440, [15.55,15.80], 16.4, 82, False),
    (["YOU","NEED","SOME"], [PINK,PINK,PINK], 440, [16.90,17.06,17.22], 17.9, 82, False),
    (["YOU","STINK"], [PINK,PINK], 440, [18.00,18.18], 18.8, 82, False),
    (["*HYGIENE"], [PINK], 530, [18.35], 18.8, 82, False),
    (["GO","GET","YOU","ONE"], [W,W,W,W], 440, [18.92,19.08,19.24,19.40], 20.1, 82, False),
    (["'PICKS","A","PERFUME'"], [GREEN,GREEN,GREEN], 440, [20.45,20.60,20.75], 21.0, 82, False),
    (["YEAH","YOU"], [W,W], 440, [21.10,21.28], 22.4, 82, False),
    (["GET","THIS"], [PINK,PINK], 530, [21.55,21.72], 22.4, 82, False),
    (["*ELDER","BROTHER"], [YEL,YEL], 440, [23.15,23.32], 25.7, 82, False),
    (["BRINGS","A","PERFUME"], [YEL,YEL,YEL], 530, [23.60,23.75,23.90], 25.7, 82, False),
    (["'SNIFF'"], [PINK], 440, [25.82], 26.25, 82, False),
    (["YOU","SMELL","GOOD","ALRIGHT","NOW"], [W,WAVE,WAVE,WAVE,W], 815, [26.30,26.55,26.80,29.15,29.75], 30.25, 82, True),
    (["PUT","IT","BACK"], [RED,RED,RED], 872, [27.15,27.28,27.41], 28.80, 82, False),
    (["BUT","DO","YOU","WANT","IT?!"], [GREEN,W,W,PINK,PINK], 815, [30.55,30.67,30.78,30.90,31.02], 31.25, 82, False),
    (["YOU","GOT","A","GIRLFRIEND?!"], [W,W,W,PINK], 455, [31.28,31.38,31.47,31.58], 32.15, 74, False),
    (["'NO?'"], [YG], 815, [32.25], 32.88, 82, False),
    (["SO","YOU","DON'T"], [W,W,RED], 815, [32.92,33.02,33.12], 34.05, 82, False),
    (["GIRLFRIEND?!"], [PINK], 872, [33.45], 34.05, 104, False),
    (["AND","YOU","WANT","COLOGNE"], [W,W,W,GREEN], 815, [34.05,34.11,34.17,34.30], 35.12, 82, False),
    (["'YES?'"], [GREEN], 815, [35.18], 35.83, 82, False),
    (["OKAY","ALRIGHT"], [BLUE,W], 780, [35.86,36.10], 36.55, 82, False),
    (["GO","GET","IT!"], [WAVE,WAVE,WAVE], 872, [36.35,36.50,36.62], 37.78, 82, True),
    (["ONE","MORE"], [YEL,YEL], 815, [38.35,38.55], 39.95, 82, False),
    (["WE","GOT","ONE","MORE"], [GREEN]*4, 845, [40.00,40.10,40.20,40.32], 41.70, 82, False),
    (["'KINDEST","STREAMER'"], [GREEN,GREEN], 872, [42.20,42.35], REF_DUR, 82, False),
]

def fit_size(words, size, maxw=690):
    f = ImageFont.truetype(FONT, size)
    w = f.getlength(" ".join(words))
    while w > maxw and size > 30:
        size = int(size * maxw / w)
        f = ImageFont.truetype(FONT, size)
        w = f.getlength(" ".join(words))
    return size

def wave_color(x, y_top, t):
    hue = ((x / 720.0) * 240.0 + t * 150.0) % 360.0
    r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.92, 1.0)
    return (int(r * 255), int(g * 255), int(b * 255))

def draw_line(d, words, colors, y_top, n_shown, size, wave, t, pop_scale_idx=None, pop_word=None):
    size = fit_size(words[:max(n_shown, 1)], size) if n_shown else size
    f = ImageFont.truetype(FONT, size)
    ws = [f.getlength(wd + " ") for wd in words]
    x = 360 - f.getlength(" ".join(words[:n_shown])) / 2
    for i in range(n_shown):
        sc = 1.0; alpha = 1.0
        if pop_word == i:
            sc = [1.55, 1.22, 1.0][pop_scale_idx]
            alpha = [0.55, 0.85, 1.0][pop_scale_idx]
        col = wave_color(x, y_top, t) if colors[i] == WAVE else colors[i]
        if isinstance(col, str):
            col = tuple(int(col[j:j+2], 16) for j in (1, 3, 5))
        if alpha < 1.0:
            col = tuple(int(c * alpha + 40 * (1 - alpha)) for c in col[:3])
        fs = int(size * sc)
        ff = ImageFont.truetype(FONT, fs)
        dy = (fs - size) // 2
        tx, ty = x - dy * 0.4, y_top - dy
        # drop shadow (original style)
        d.text((tx + 3, ty + 3), words[i], font=ff, fill=(15, 8, 8, 170))
        d.text((tx, ty), words[i], font=ff, fill=col, stroke_width=3, stroke_fill=(12, 10, 10, 255))
        x += ws[i]

def hearts_big(d):
    hx, hy, s = 495, 700, 150
    r = s // 2.6
    d.ellipse((hx - r*1.6, hy - r, hx + r*0.2, hy + r), fill="#FF2233", outline="white", width=5)
    d.ellipse((hx - r*0.2, hy - r, hx + r*1.6, hy + r), fill="#FF2233", outline="white", width=5)
    d.polygon([(hx - r*1.55, hy + r*0.35), (hx + r*1.55, hy + r*0.35), (hx, hy + r*2.0)],
              fill="#FF2233", outline="white")
    d.ellipse((hx - r*1.0, hy - r*0.55, hx - r*0.35, hy - r*0.05), fill="white")

def shocked_face(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill="#FFE94A", outline="black", width=3)
    er = max(2, r // 4)
    d.ellipse((x - r//2 - er, y - r//3 - er, x - r//2 + er, y - r//3 + er), fill="black")
    d.ellipse((x + r//2 - er, y - r//3 - er, x + r//2 + er, y - r//3 + er), fill="black")
    d.ellipse((x - r//3, y + r//5, x + r//3, y + r*3//4), fill="black")

print("== rendering video segs ==")
seg_files = []
for i, (t0, t1, src, tin, crop) in enumerate(SEGS):
    dur = round(t1 - t0, 3)
    out = f"{WORK}/seg_{i:02d}.mp4"
    r = subprocess.run([FF, "-y", "-v", "error", "-ss", str(tin), "-t", str(dur), "-i", src,
                        "-vf", f"crop={crop},scale=720:960,fps=30",
                        "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                        "-c:a", "aac", "-b:a", "160k", "-t", str(dur), out],
                       capture_output=True, text=True)
    assert r.returncode == 0, f"seg {i}: {r.stderr[-300:]}"
    seg_files.append(out)
print("segs ok")

print("== concat ==")
lst = f"{WORK}/list.txt"
with open(lst, "w") as f:
    for s in seg_files:
        f.write(f"file '{os.path.abspath(s)}'\n")
pre = f"{WORK}/pre.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", pre],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-400:]

print("== text layer ==")
N = int(REF_DUR * FPS) + 2
for k in range(N):
    t = k / FPS
    im = Image.new("RGBA", (720, 960), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for t0, t1, col in WASHES:
        if t0 <= t < t1:
            d.rectangle((0, 0, 720, 960), fill=col)
    for words, colors, y_top, pops, t_end, size, wave in LINES:
        if t < pops[0] or t >= t_end:
            continue
        n = 0; pop_idx = None; pop_word = None
        for j, pt in enumerate(pops):
            if t >= pt:
                n = j + 1
                age = t - pt
                if age < 3 / FPS:
                    pop_word = j
                    pop_idx = min(int(age * FPS), 2)
        draw_line(d, words, colors, y_top, n, size, wave, t, pop_idx, pop_word)
    if 9.75 <= t < 10.5:
        shocked_face(d, 322, 412, 26)
    if t >= 42.2:
        hearts_big(d)
    im.save(f"{WORK}/tx_{k:05d}.png")
print("text frames done")

print("== brandbar ==")
bar = Image.new("RGBA", (720, 48), (0, 0, 0, 0))
d = ImageDraw.Draw(bar)
d.rectangle((0, 0, 720, 48), fill=(10, 10, 12, 165))
font = ImageFont.truetype(FONT, 28)
d.text((360, 24), "NoContext", font=font, fill="white", anchor="mm", stroke_width=1, stroke_fill="black")
d.ellipse((300, 18, 316, 34), fill="#FF2233")
bar.save(f"{WORK}/brandbar.png")

print("== final ==")
final = f"{BASE}/NoContext-RIGHT-PERSON-REBUILT-V7.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-i", pre,
                    "-framerate", str(FPS), "-i", f"{WORK}/tx_%05d.png",
                    "-i", f"{WORK}/brandbar.png",
                    "-i", f"{BASE}/REFERENCE.mp4",
                    "-filter_complex",
                    "[1:v]format=rgba[tx];[0:v][tx]overlay=0:0[v1];[v1][2]overlay=0:912[vout]",
                    "-map", "[vout]", "-map", "3:a",
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(REF_DUR), final],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
print("FINAL:", final)
