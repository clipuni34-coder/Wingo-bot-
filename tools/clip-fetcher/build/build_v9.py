#!/usr/bin/env python3
"""RIGHT-PERSON rebuild V9 — V8 on the ORIGINAL's full 3:4 canvas (ref = its
center 78% crop): blurred edge-fill margins, full un-clipped lines, text on the
original layout grid. Built on the original's own frames:
every shot/cut/flash/heart is the original's, pixel-identical. The text layer is
re-rendered cleanly on top (soft plates mask the baked captions), plus the
NoContext brandbar. Text engine = V7 (speech-paced pops, color waves)."""
import subprocess, os, colorsys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = "production/rightperson/rebuild"
WORK = f"{BASE}/work9"
os.makedirs(WORK, exist_ok=True)
FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
FONT = "production/fonts/Anton.ttf"
REF_DUR = 43.9256
FPS = 25
SX = 0.78   # table -> canvas scale (720-table -> 720x960 canvas at ref x1.25)
OX, OY = 79, 105  # ref content placement on canvas

W = "#FFFFFF"; RED = "#FF2020"; PINK = "#FF2D8E"; GREEN = "#22E83B"
YEL = "#FFE94A"; YG = "#D8E82E"; BLUE = "#2E9BFF"; WAVE = "WAVE"

# (words, colors, y_top, pop_times, t_end, size, wave)  — V7 table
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
    (["IN","USD"], [W,GREEN], 530, [8.35,8.55], 8.9, 82, False),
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
    (["YOU","SMELL","GOOD","ALRIGHT","NOW"], [W,WAVE,WAVE,WAVE,W], 450, [26.30,26.55,26.80,29.15,29.75], 30.25, 82, True),
    (["PUT","IT","BACK"], [RED,RED,RED], 530, [27.15,27.28,27.41], 28.80, 82, False),
    (["BUT","DO","YOU","WANT","IT?!"], [GREEN,W,W,PINK,PINK], 450, [30.55,30.67,30.78,30.90,31.02], 31.25, 82, False),
    (["YOU","GOT","A","GIRLFRIEND?!"], [W,W,W,PINK], 455, [31.28,31.38,31.47,31.58], 32.15, 74, False),
    (["'NO?'"], [YG], 450, [32.25], 32.88, 82, False),
    (["SO","YOU","DON'T","WANT","A"], [W,W,RED,PINK,PINK], 455, [32.92,33.02,33.12,33.42,33.52], 34.05, 82, False),
    (["GIRLFRIEND?!"], [PINK], 545, [33.58], 34.05, 104, False),
    (["AND","YOU","WANT","COLOGNE"], [W,W,W,GREEN], 450, [34.05,34.11,34.17,34.30], 35.12, 82, False),
    (["'YES?'"], [GREEN], 450, [35.18], 35.83, 82, False),
    (["OKAY","ALRIGHT"], [BLUE,W], 450, [35.86,36.10], 36.55, 82, False),
    (["GO","GET","IT!"], [WAVE,WAVE,WAVE], 530, [36.35,36.50,36.62], 37.78, 82, True),
    (["ONE","MORE"], [YEL,YEL], 455, [38.35,38.55], 39.95, 82, False),
    (["WE","GOT","ONE","MORE"], [GREEN]*4, 465, [40.00,40.10,40.20,40.32], 41.70, 82, False),
    (["'KINDEST","STREAMER'"], [GREEN,GREEN], 570, [42.20,42.35], REF_DUR, 82, False),
]

def fit_size(words, size, maxw=830):
    f = ImageFont.truetype(FONT, size)
    w = f.getlength(" ".join(words))
    while w > maxw and size > 30:
        size = int(size * maxw / w)
        f = ImageFont.truetype(FONT, size)
        w = f.getlength(" ".join(words))
    return size

def wave_color(x, t):
    hue = ((x / 720.0) * 240.0 + t * 150.0) % 360.0
    r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.92, 1.0)
    return (int(r * 255), int(g * 255), int(b * 255))

def plate_sprite(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 3, fill=(8, 6, 8, 198))
    return im.filter(ImageFilter.GaussianBlur(9))

# pre-render plates sized to each line (full text width, generous height)
PLATES = []
for words, colors, y_top, pops, t_end, size, wave in LINES:
    fs = int(fit_size(words, size) * SX)
    f = ImageFont.truetype(FONT, fs)
    wpx = int(f.getlength(" ".join(words)) * SX + 70)
    hpx = int(fs * 1.9)
    PLATES.append((plate_sprite(wpx, hpx), int(360 * SX + OX - wpx / 2), int(y_top * SX + OY - hpx * 0.36)))

def draw_line(d, words, colors, y_top, n_shown, size, wave, t, pop_scale_idx=None, pop_word=None):
    size = fit_size(words[:max(n_shown, 1)], size) if n_shown else size
    fs0 = int(size * SX)
    f = ImageFont.truetype(FONT, fs0)
    ws = [f.getlength(wd + " ") for wd in words]
    x = 360 * SX + OX - f.getlength(" ".join(words[:n_shown])) / 2
    for i in range(n_shown):
        sc = 1.0; alpha = 1.0
        if pop_word == i:
            sc = [1.55, 1.22, 1.0][pop_scale_idx]
            alpha = [0.55, 0.85, 1.0][pop_scale_idx]
        col = wave_color((x - OX) / SX, t) if colors[i] == WAVE else colors[i]
        if isinstance(col, str):
            col = tuple(int(col[j:j+2], 16) for j in (1, 3, 5))
        if alpha < 1.0:
            col = tuple(int(c * alpha + 40 * (1 - alpha)) for c in col[:3])
        fs = int(fs0 * sc)
        ff = ImageFont.truetype(FONT, fs)
        dy = (fs - fs0) // 2
        tx, ty = x - dy * 0.4, y_top * SX + OY - dy
        d.text((tx + 2, ty + 2), words[i], font=ff, fill=(15, 8, 8, 170))
        d.text((tx, ty), words[i], font=ff, fill=col, stroke_width=2, stroke_fill=(12, 10, 10, 255))
        x += ws[i]

print("== text layer (720x960 canvas) ==")
N = int(REF_DUR * FPS) + 2
for k in range(N):
    t = k / FPS
    im = Image.new("RGBA", (720, 960), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, (words, colors, y_top, pops, t_end, size, wave) in enumerate(LINES):
        if t < pops[0] - 0.45 or t >= t_end:  # plate leads the baked pop by 0.45s
            continue
        plate, px, py = PLATES[li]
        im.paste(plate, (px, py), plate)
        if t < pops[0]:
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
final = f"{BASE}/NoContext-RIGHT-PERSON-REBUILT-V9.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-i", f"{BASE}/REFERENCE.mp4",
                    "-framerate", str(FPS), "-i", f"{WORK}/tx_%05d.png",
                    "-i", f"{WORK}/brandbar.png",
                    "-filter_complex",
                    "[0:v]scale=562:750:flags=lanczos[b];"
                    "[b]split[b1][b2];[b2]scale=720:960,gblur=sigma=22[bg];"
                    "[bg][b1]overlay=79:105[base];"
                    "[1:v]format=rgba[tx];"
                    "[base][tx]overlay=0:0[v1];[v1][2]overlay=0:912[vout]",
                    "-map", "[vout]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(REF_DUR), final],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
print("FINAL:", final)
