#!/usr/bin/env python3
"""TIKTOK CUT V2 — speech-aligned rebuild. SEGS come from map_audio.py v2
(reference-audio <-> raw-clip band-energy correlation + Viterbi), so every word
of raw speech lands exactly where the captions pop. Audio = raw speech over a
ducked continuous reference music bed (sample-aligned doubling, no seam
breaks). No third-party overlays: A/C crop "420:560:80:215", B crop "309:412:70:331"."""
import subprocess, os, colorsys, importlib.util
from PIL import Image, ImageDraw, ImageFont

BASE = "production/rightperson/rebuild"
RAW = f"{BASE}/raw"
WORK = f"{BASE}/work12"
os.makedirs(WORK, exist_ok=True)
FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
FONT = "production/fonts/Anton.ttf"
REF_DUR = 43.9256
FPS = 25

spec = importlib.util.spec_from_file_location("segs_auto", f"{BASE}/segs_auto.py")
_sa = importlib.util.module_from_spec(spec); spec.loader.exec_module(_sa)
SEGS = _sa.SEGS  # (t0, t1, clip, raw_t)

W = "#FFFFFF"; RED = "#FF2020"; PINK = "#FF2D8E"; GREEN = "#22E83B"
YEL = "#FFE94A"; YG = "#D8E82E"; BLUE = "#2E9BFF"; WAVE = "WAVE"

SRCS = {
    "A": f"{RAW}/7392304618337848608.mp4",
    "B": f"{RAW}/7392301222708956462.mp4",
    "C": f"{RAW}/7392285281602309408.mp4",
}
CROPS = {
    "A": "576:768:0:0",      # full width: clean of subs/sticker at all used moments
    "B": "288:384:144:328",  # clean band y328-712 (title ends 327, pill starts 715)
    "C": "576:768:0:20",
}
B_W, B_H, B_Y, B_XMAX = 288, 384, 328, 288

import numpy as np

def pick_b_x(ref_t, raw_t):
    """Pick B's crop x so the framing best matches the original's shot."""
    try:
        subprocess.run([FF, "-y", "-v", "error", "-ss", str(ref_t), "-i", f"{BASE}/REFERENCE.mp4",
                        "-frames:v", "1", "-q:v", "3", "/tmp/px_ref.jpg"], check=True)
        subprocess.run([FF, "-y", "-v", "error", "-ss", str(raw_t), "-i", SRCS["B"],
                        "-frames:v", "1", "-q:v", "3", "/tmp/px_raw.jpg"], check=True)
        ref = np.asarray(Image.open("/tmp/px_ref.jpg").convert("L").resize((72, 96)), dtype=np.float32)
        raw = Image.open("/tmp/px_raw.jpg").convert("L")
        best, bx = 1e18, 144
        for x in range(0, B_XMAX + 1, 6):
            win = np.asarray(raw.crop((x, B_Y, x + B_W, B_Y + B_H)).resize((72, 96)), dtype=np.float32)
            e = float((((ref - ref.mean()) - (win - win.mean())) ** 2).mean())
            if e < best:
                best, bx = e, x
        return bx
    except Exception:
        return 144

WASHES = [
    (1.9, 3.55, (235, 40, 30, 155)),
    (4.5, 4.85, (200, 230, 30, 150)), (9.0, 9.35, (255, 255, 255, 165)),
    (20.2, 20.55, (30, 220, 40, 130)), (32.2, 32.55, (200, 230, 30, 150)),
    (35.15, 35.5, (30, 220, 40, 130)), (39.95, 40.55, (30, 220, 40, 130)),
]

# (words, colors, y_top, pop_times, t_end, size, wave) — V9 final truth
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

def fit_size(words, size, maxw=660):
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

def draw_line(d, words, colors, y_top, n_shown, size, wave, t, pops):
    size = fit_size(words[:max(n_shown, 1)], size) if n_shown else size
    f = ImageFont.truetype(FONT, size)
    ws = [f.getlength(wd + " ") for wd in words]
    x = 360 - f.getlength(" ".join(words[:n_shown])) / 2
    for i in range(n_shown):
        # pop animation: snap in small, overshoot, settle — quick and punchy
        age = t - pops[i]
        u = min(1.0, max(0.0, age / 0.22))
        if u < 0.55:
            e = u / 0.55
            sc = 0.45 + 0.67 * e * (2.0 - e)      # grow to 1.12
        else:
            e = (u - 0.55) / 0.45
            sc = 1.12 - 0.12 * e * (2.0 - e)      # settle to 1.0
        alpha = min(1.0, 0.5 + 4.0 * u)           # near-instant brighten
        rise = (1.0 - u) * 4.0
        col = wave_color(x, t) if colors[i] == WAVE else colors[i]
        if isinstance(col, str):
            col = tuple(int(col[j:j+2], 16) for j in (1, 3, 5))
        if alpha < 1.0:
            col = tuple(int(c * alpha + 40 * (1 - alpha)) for c in col[:3])
        fs = int(size * sc)
        ff = ImageFont.truetype(FONT, fs)
        dy = (fs - size) // 2
        tx, ty = x - dy * 0.4, y_top - dy - rise
        d.text((tx + 3, ty + 3), words[i], font=ff, fill=(15, 8, 8, int(170 * alpha)))
        d.text((tx, ty), words[i], font=ff, fill=col, stroke_width=3, stroke_fill=(12, 10, 10, 255))
        x += ws[i]

def hearts_top(d):
    for hx, hy, s in [(322, 150, 120), (412, 128, 150)]:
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
prev_bx = 144
for i, (t0, t1, vclip, vraw, aclip, araw) in enumerate(SEGS):
    clip, tin = vclip, vraw
    dur = round(t1 - t0, 3)
    if clip == "B":
        bx = pick_b_x((t0 + t1) / 2, tin + dur / 2) if aclip != "REF" else prev_bx
        prev_bx = bx
        crop = f"{B_W}:{B_H}:{bx}:{B_Y}"
    else:
        crop = CROPS[clip]
    out = f"{WORK}/seg_{i:02d}.mp4"
    r = subprocess.run([FF, "-y", "-v", "error", "-ss", str(tin), "-t", str(dur), "-i", SRCS[clip],
                        "-vf", f"crop={crop},scale=720:960,fps=30",
                        "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                        "-an", "-t", str(dur), out],
                       capture_output=True, text=True)
    assert r.returncode == 0, f"seg {i}: {r.stderr[-300:]}"
    assert os.path.getsize(out) > 2000, f"seg {i} EMPTY"
    seg_files.append(out)
print(f"{len(seg_files)} segs ok")

print("== concat video ==")
lst = f"{WORK}/list.txt"
with open(lst, "w") as f:
    for s in seg_files:
        f.write(f"file '{os.path.abspath(s)}'\n")
pre = f"{WORK}/pre.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-an", pre],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-400:]

print("== audio assembly (continuous-music mix) ==")
import wave as wavemod
ASR = 44100
def load_wav(path, tag):
    tmp = f"{WORK}/aud_{tag}.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", path, "-ac", "2", "-ar", str(ASR),
                    "-c:a", "pcm_s16le", tmp], check=True)
    w = wavemod.open(tmp)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return x.reshape(-1, 2)

import numpy as np
AUDW = {k: load_wav(v, k) for k, v in SRCS.items()}
AUDW["REF"] = load_wav(f"{BASE}/REFERENCE.mp4", "REF")
N = int(REF_DUR * ASR) + ASR // 10
ref = AUDW["REF"]

# Layer 1: continuous music bed = the reference's own mix, ducked to 18%
# under raw-speech segs and full level on reference-audio segs. The raw speech
# is sample-aligned with the bed's speech, so the ducked bed doubles it cleanly
# instead of echoing. Music never cuts out; 0.22 s smoothing kills seam clicks.
bed = np.zeros((N, 2), dtype=np.float32)
n = min(N, len(ref))
bed[:n] = ref[:n]
gain = np.full(N, 0.30, dtype=np.float32)
for (t0, t1, vclip, vraw, aclip, araw) in SEGS:
    if aclip == "REF":
        gain[int(round(t0 * ASR)):int(round(t1 * ASR))] = 1.0
k = int(0.22 * ASR)
gain = np.convolve(gain, np.ones(k, dtype=np.float32) / k, mode="same")
gain = np.clip(gain, 0.0, 1.0)
out = bed * gain[:, None]

# Layer 2: raw speech segs on top, 40 ms edge fades (click-free)
for (t0, t1, vclip, vraw, aclip, araw) in SEGS:
    if aclip == "REF":
        continue
    i0 = int(round(t0 * ASR)); i1 = int(round(t1 * ASR))
    a0 = int(round(araw * ASR))
    src = AUDW[aclip]
    sl = src[a0:a0 + (i1 - i0)].copy()
    if len(sl) < i1 - i0:
        sl = np.vstack([sl, np.zeros((i1 - i0 - len(sl), 2), dtype=np.float32)])
    f = min(int(0.04 * ASR), (i1 - i0) // 2)
    if f > 0:
        ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
        sl[:f] *= ramp
        sl[-f:] *= ramp[::-1]
    out[i0:i1] += sl

# DC removal + peak-safe level (no AAC intersample crackle)
out -= out.mean(axis=0, keepdims=True)
peak = float(np.abs(out).max())
if peak > 0.89:
    out *= 0.89 / peak
awav = f"{WORK}/final_aud.wav"
w = wavemod.open(awav, "wb")
w.setnchannels(2); w.setsampwidth(2); w.setframerate(ASR)
w.writeframes((out * 32767).astype(np.int16).tobytes())
w.close()
print(f"audio assembled (peak {peak:.3f})")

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
        n = 0
        for j, pt in enumerate(pops):
            if t >= pt:
                n = j + 1
        draw_line(d, words, colors, y_top, n, size, wave, t, pops)
    if 9.75 <= t < 10.5:
        shocked_face(d, 322, 412, 26)
    if t >= 42.2:
        hearts_top(d)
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
final = f"{BASE}/NoContext-RIGHT-PERSON-TIKTOK-CUT-V2.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-i", pre,
                    "-framerate", str(FPS), "-i", f"{WORK}/tx_%05d.png",
                    "-i", f"{WORK}/brandbar.png",
                    "-i", awav,
                    "-filter_complex",
                    "[1:v]format=rgba[tx];[0:v][tx]overlay=0:0[v1];[v1][2]overlay=0:912[vout]",
                    "-map", "[vout]", "-map", "3:a",
                    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(REF_DUR), final],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
print("FINAL:", final)
