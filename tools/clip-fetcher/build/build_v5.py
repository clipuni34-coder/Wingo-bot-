#!/usr/bin/env python3
"""RIGHT-PERSON rebuild V5 — corrected words (GIRLFRIEND), word-level colors,
custom reveal timing per word, 'YES?' beat, speech-aligned."""
import subprocess, os
from PIL import Image, ImageDraw, ImageFont

BASE = "production/rightperson/rebuild"
RAW = f"{BASE}/raw"
WORK = f"{BASE}/work5"
os.makedirs(WORK, exist_ok=True)
FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffprobe"
FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
FONT = "production/fonts/Anton.ttf"
G, Y, P, W = "#3BE83B", "#FFE94A", "#FF3D84", "#FFFFFF"
REF_DUR = 43.9256

CROP_A = "450:600:63:335"
CROP_B = "450:600:63:85"
SRC_A = f"{RAW}/7392301222708956462.mp4"
SRC_B = f"{RAW}/7392304618337848608.mp4"

WASH_YG = (200, 230, 30, 150)
WASH_W = (255, 255, 255, 165)
WASH_G = (30, 220, 40, 130)

# item: (words, colors, pos, delays)  delays = absolute reveal time per word (s)
SEGS = [
    (0.0, 1.8, SRC_A, 10.0, CROP_A, None, []),
    (1.8, 3.6, SRC_A, 2.0, CROP_A, None, [(["29,000"], [G], "c", [0.15])]),
    (3.6, 4.5, SRC_B, 18.5, CROP_B, None, [(["FOR","SOME","COLOGNE"], [P,P,P], "c", [0.05,0.2,0.35]), (["STINKY"], [P], "tl", [0.1])]),
    (4.5, 5.4, SRC_B, 20.0, CROP_B, WASH_YG, [(["YOU","KIDDING","ME"], [P,P,P], "t", [0.45,0.6,0.75])]),
    (5.4, 6.0, SRC_B, 29.5, CROP_B, None, [(["29,000"], [G], "c", [0.1])]),
    (6.0, 6.5, SRC_B, 30.0, CROP_B, None, [(["$29,000","USD?"], [G,G], "c", [0.06,0.3])]),
    (6.5, 7.0, SRC_B, 30.5, CROP_B, None, [(["NO"], [P], "c", [0.08])]),
    (7.0, 7.5, SRC_B, 31.0, CROP_B, None, [(["NO","FOR","REAL"], [P,P,P], "t", [0.06,0.18,0.3])]),
    (7.5, 8.9, SRC_B, 43.5, CROP_B, None, [(["WHAT","IS","THAT","CONVERTED"], [Y,Y,Y,Y], "t", [0.15,0.3,0.45,0.6]), (["IN","USD"], [Y,Y], "t2", [0.95,1.15])]),
    (8.9, 9.5, SRC_A, 24.0, CROP_A, WASH_W, []),
    (9.5, 10.5, SRC_A, 25.0, CROP_A, None, [(["OH"], [P], "c", [0.25]), (["DOLLAR"], [P], "cr", [0.5])]),
    (10.5, 11.3, SRC_A, 26.5, CROP_A, None, [(["'THAT'S","GOOD'"], [G,G], "c", [0.1,0.3])]),
    (11.3, 13.9, SRC_B, 36.0, CROP_B, None, [(["*ASKING","TO","BUY","FOR","HIM"], [Y,Y,Y,Y,Y], "t", [0.2,0.32,0.44,0.56,0.68]), (["ONE","TOO"], [Y,Y], "t2", [1.0,1.15])]),
    (13.9, 14.5, SRC_A, 32.5, CROP_A, None, [(["'SNIFF'"], [P], "cr", [0.1])]),
    (14.5, 15.4, SRC_A, 33.5, CROP_A, None, []),
    (15.4, 16.4, SRC_A, 22.0, CROP_A, None, [(["FUCKING","STINK"], [P,P], "tr", [0.15,0.4])]),
    (16.4, 17.9, SRC_A, 20.0, CROP_A, None, [(["YOU","NEED","SOME"], [P,P,P], "c", [0.5,0.66,0.82])]),
    (17.9, 18.8, SRC_A, 21.0, CROP_A, None, [(["YOU","STINK"], [P,P], "c", [0.1,0.28]), (["*HYGIENE"], [P], "tr", [0.45])]),
    (18.8, 20.1, SRC_A, 23.0, CROP_A, None, [(["GO","GET","YOU","ONE"], [W,W,W,W], "c", [0.12,0.28,0.44,0.6])]),
    (20.1, 21.0, SRC_A, 15.5, CROP_A, WASH_G, [(["'PICKS","A","PERFUME'"], [G,G,G], "c", [0.35,0.5,0.65])]),
    (21.0, 22.4, SRC_A, 84.0, CROP_A, None, [(["YEAH","YOU"], [W,W], "tl", [0.1,0.28]), (["GET","THIS"], [P,P], "lr", [0.55,0.72])]),
    (22.4, 23.0, SRC_A, 85.5, CROP_A, None, []),
    (23.0, 25.7, SRC_A, 86.0, CROP_A, None, [(["*ELDER","BROTHER"], [Y,Y], "t", [0.15,0.32]), (["BRINGS","A","PERFUME"], [Y,Y,Y], "t2", [0.6,0.75,0.9])]),
    (25.7, 26.6, SRC_A, 90.0, CROP_A, None, [(["'SNIFF'"], [P], "c", [0.12])]),
    (26.6, 30.4, SRC_A, 92.0, CROP_A, None, [(["YOU","SMELL","GOOD","ALRIGHT","NOW"], [W,P,W,P,W], "c", [0.15,0.45,0.75,2.55,3.15])]),
    (30.4, 31.2, SRC_B, 46.5, CROP_B, None, [(["BUT","DO","YOU","WANT","IT?!"], [W,W,W,P,P], "c", [0.08,0.2,0.32,0.46,0.62])]),
    (31.2, 32.2, SRC_B, 47.5, CROP_B, None, [(["YOU","GOT","A","GIRLFRIEND?!"], [W,W,W,P], "c", [0.1,0.25,0.4,0.58])]),
    (32.2, 32.9, SRC_B, 48.0, CROP_B, WASH_YG, [(["'NO?'"], [W], "c", [0.18])]),
    (32.9, 34.0, SRC_B, 48.5, CROP_B, None, [(["SO","YOU","DON'T","WANT","A"], [W,W,P,P,P], "c", [0.12,0.26,0.42,0.56,0.72])]),
    (34.0, 35.2, SRC_A, 68.0, CROP_A, None, [(["AND","YOU","WANT","COLOGNE"], [W,W,W,G], "c", [0.15,0.3,0.45,0.75])]),
    (35.2, 36.4, SRC_A, 69.5, CROP_A, WASH_G, [(["'YES?'"], [W], "t", [0.2])]),
    (36.4, 38.3, SRC_B, 4.5, CROP_B, None, [(["YOU","SMELL"], [P,P], "cl", [0.15,0.35])]),
    (38.3, 40.2, SRC_A, 76.0, CROP_A, None, [(["ONE","MORE"], [Y,Y], "c", [0.15,0.35])]),
    (40.2, 42.0, SRC_A, 78.0, CROP_A, WASH_G, [(["GO","GET","IT"], [G,G,G], "bl", [0.12,0.3,0.48]), (["WE","GOT","ONE","MORE"], [G,G,G,G], "br", [0.35,0.55,0.75,0.95])]),
    (42.0, REF_DUR, SRC_A, 95.5, CROP_A, None, [(["'KINDEST","STREAMER'"], [G,G], "bc", [0.15,0.4])]),
]
HEARTS_SEG = len(SEGS) - 1
FACE_SEG = 10

POS = {
    "c": (360, 420, "mm"), "t": (360, 110, "ma"), "t2": (360, 185, "ma"),
    "tl": (185, 385, "mm"), "tr": (535, 365, "mm"), "cr": (505, 435, "mm"),
    "lr": (255, 485, "mm"), "cl": (200, 430, "mm"), "bl": (180, 715, "mm"),
    "br": (520, 630, "mm"), "bc": (360, 730, "mm"),
}

def tsize(s):
    return 62 if len(s) <= 12 else (48 if len(s) <= 20 else 38)

def draw_words(d, words, colors, pos, n):
    x, y, anchor = POS[pos]
    full = " ".join(words)
    font = ImageFont.truetype(FONT, tsize(full))
    widths = [font.getlength(w + " ") for w in words]
    total = sum(widths[:n])
    x0 = {"mm": x - font.getlength(" ".join(words[:n])) / 2, "ma": x - font.getlength(" ".join(words[:n])) / 2,
          "mb": x - font.getlength(" ".join(words[:n])) / 2}.get(anchor, x)
    cx = x0
    for i in range(n):
        d.text((cx, y), words[i], font=font, fill=colors[i], anchor="la",
               stroke_width=2, stroke_fill="black")
        cx += widths[i]

def draw_line_stack(d, items_state):
    for words, colors, pos, shown in items_state:
        draw_words(d, words, colors, pos, shown)

def shocked_face(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill="#FFE94A", outline="black", width=3)
    er = max(2, r // 4)
    d.ellipse((x - r//2 - er, y - r//3 - er, x - r//2 + er, y - r//3 + er), fill="black")
    d.ellipse((x + r//2 - er, y - r//3 - er, x + r//2 + er, y - r//3 + er), fill="black")
    d.ellipse((x - r//3, y + r//5, x + r//3, y + r*3//4), fill="black")

def hearts_draw(d):
    for hx, hy, s in [(150, 470, 95), (575, 440, 110)]:
        r = s // 2.6
        d.ellipse((hx - r*1.6, hy - r, hx + r*0.2, hy + r), fill="#FF2233", outline="white", width=4)
        d.ellipse((hx - r*0.2, hy - r, hx + r*1.6, hy + r), fill="#FF2233", outline="white", width=4)
        d.polygon([(hx - r*1.55, hy + r*0.35), (hx + r*1.55, hy + r*0.35), (hx, hy + r*2.0)],
                  fill="#FF2233", outline="white")

def build_stages(idx, dur, texts, hearts, face):
    events = []
    for i, (words, colors, pos, delays) in enumerate(texts):
        for k, dl in enumerate(delays):
            events.append((dl, i, k + 1))
    events.sort(key=lambda e: e[0])
    out = []
    state = {i: 0 for i in range(len(texts))}
    for j, (start, i, n) in enumerate(events):
        state[i] = n
        im = Image.new("RGBA", (720, 960), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for t_i, (words, colors, pos, _) in enumerate(texts):
            if state[t_i] > 0:
                draw_words(d, words, colors, pos, state[t_i])
        if face and state.get(0, 0) >= 1:
            shocked_face(d, 322, 412, 26)
        if hearts and j == len(events) - 1:
            hearts_draw(d)
        p = f"{WORK}/ov_{idx}_{j}.png"
        im.save(p)
        end = events[j + 1][0] if j + 1 < len(events) else dur + 0.5
        out.append((p, start, end))
    return out

print("== rendering segs ==")
seg_files = []
for i, (t0, t1, src, tin, crop, flash, texts) in enumerate(SEGS):
    dur = round(t1 - t0, 3)
    stages = build_stages(i, dur, texts, hearts=(i == HEARTS_SEG), face=(i == FACE_SEG))
    out = f"{WORK}/seg_{i:02d}.mp4"
    inputs = [FF, "-y", "-v", "error", "-ss", str(tin), "-t", str(dur), "-i", src]
    for p, _, _ in stages:
        inputs += ["-i", p]
    if flash:
        w = Image.new("RGBA", (720, 960), flash)
        w.save(f"{WORK}/wash_{i}.png")
        inputs += ["-i", f"{WORK}/wash_{i}.png"]
    fc = f"[0:v]crop={crop},scale=720:960,fps=60[v0]"
    prev = "v0"
    if flash:
        gi = len(stages) + 1
        fc += f";[{prev}][{gi}]overlay=0:0:enable='lt(t,0.32)'[vw]"
        prev = "vw"
    for j, (p, s, e) in enumerate(stages):
        fc += f";[{prev}][{j+1}]overlay=0:0:enable='between(t,{s:.3f},{e:.3f})'[v{j+1}]"
        prev = f"v{j+1}"
    fc += f";[{prev}]format=yuv420p[vout]"
    cmd = inputs + ["-filter_complex", fc, "-map", "[vout]", "-map", "0:a?",
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", str(dur), out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"SEG {i} FAILED:\n{r.stderr[-500:]}")
        raise SystemExit(1)
    seg_files.append(out)
    print(f"seg {i:02d} ok [{t0}-{t1}]")

print("== concat ==")
lst = f"{WORK}/list.txt"
with open(lst, "w") as f:
    for s in seg_files:
        f.write(f"file '{os.path.abspath(s)}'\n")
pre = f"{WORK}/pre.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", pre],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-500:]

print("== brandbar ==")
bar = Image.new("RGBA", (720, 48), (0, 0, 0, 0))
d = ImageDraw.Draw(bar)
d.rectangle((0, 0, 720, 48), fill=(10, 10, 12, 165))
font = ImageFont.truetype(FONT, 28)
d.text((360, 24), "NoContext", font=font, fill="white", anchor="mm", stroke_width=1, stroke_fill="black")
d.ellipse((300, 18, 316, 34), fill="#FF2233")
bar.save(f"{WORK}/brandbar.png")

print("== final ==")
final = f"{BASE}/NoContext-RIGHT-PERSON-REBUILT-V5.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-i", pre, "-i", f"{BASE}/REFERENCE.mp4",
                    "-i", f"{WORK}/brandbar.png",
                    "-filter_complex", "[0:v][2]overlay=0:912[vout]",
                    "-map", "[vout]", "-map", "1:a",
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(REF_DUR), final],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
print("FINAL:", final)
