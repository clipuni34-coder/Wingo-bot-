#!/usr/bin/env python3
"""beat_sync.py — snap every seg boundary to the music's beat grid and split
long segs into on-beat cuts (the original is a beat-locked edit). Speech stays
at its timeline position: moving a boundary only pulls adjacent source
material, and only when the seam region is word-free (speech-band guard)."""
import importlib.util, subprocess, numpy as np, wave

FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
BASE = "production/rightperson/rebuild"
SR = 16000
POOL = [("B", 33.5), ("A", 21.0), ("B", 46.5), ("C", 34.5), ("B", 76.5),
        ("A", 28.5), ("B", 80.5), ("A", 13.5), ("B", 85.5), ("C", 37.0),
        ("B", 89.5), ("A", 55.5), ("B", 91.5)]

def wav16k(path, tag):
    o = f"/tmp/bs_{tag}.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), o], check=True)
    w = wave.open(o); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close(); return x

ref = wav16k(f"{BASE}/REFERENCE.mp4", "ref")

# --- beat grid: spectral-flux onset envelope + autocorrelation tempo/phase ---
nfft, hop = 512, 160
nf = 1 + (len(ref) - nfft) // hop
idx = np.arange(nfft)[None, :] + hop * np.arange(nf)[:, None]
frames = ref[idx] * np.hanning(nfft)[None, :]
S = np.abs(np.fft.rfft(frames, axis=1))
flux = np.maximum(S[1:] - S[:-1], 0).sum(axis=1)
flux = np.concatenate([[0], flux])
flux = (flux - flux.mean()) / (flux.std() + 1e-8)
acf = np.correlate(flux, flux, "full")[len(flux) - 1:]
lags = np.arange(35, 111)  # 0.35–1.10 s
P = int(lags[np.argmax(acf[lags])])
phase_scores = [flux[ph::P].sum() for ph in range(P)]
ph = int(np.argmax(phase_scores))
beats = [(ph + k * P) * hop / SR for k in range(int(44.5 * SR / hop / P))]
print(f"tempo: {60.0 / (P * hop / SR):.1f} BPM  period {P * hop / SR:.3f}s  beats: {len(beats)}")

# --- speech-band energy for the word-gap guard ---
Sp = S.copy()
freqs = np.fft.rfftfreq(nfft, 1 / SR)
band = (freqs >= 300) & (freqs <= 3500)
sp_env = (Sp[:, band] ** 2).mean(axis=1)
sp_env = np.sqrt(sp_env + 1e-9)
med = float(np.median(sp_env)) + 1e-9
mad = float(np.median(np.abs(sp_env - med))) + 1e-9
thr = med + 0.9 * mad  # words spike well above the music floor

def is_gap(t):
    i = int(t * SR / hop)
    a, b = max(0, i - 6), min(len(sp_env), i + 6)
    return float(sp_env[a:b].max()) < thr

def nearest_beat(b):
    cands = sorted([x for x in beats if abs(x - b) <= 0.30], key=lambda x: abs(x - b))
    for c in cands:
        if is_gap(c):
            return c
    return None

spec = importlib.util.spec_from_file_location("segs", f"{BASE}/segs_auto.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SEGS = [list(s) for s in m.SEGS]

# --- snap internal boundaries to beats ---
bounds = sorted({round(s[0], 4) for s in SEGS} | {round(s[1], 4) for s in SEGS})
snap = {}
for b in bounds[1:-1]:
    nb = nearest_beat(b)
    if nb is not None and not any(abs(nb - v) < 0.2 for v in snap.values()):
        snap[b] = round(nb, 4)
print(f"snapped {len(snap)}/{len(bounds) - 2} boundaries")

out = []
for s in SEGS:
    t0 = snap.get(round(s[0], 4), s[0])
    t1 = snap.get(round(s[1], 4), s[1])
    d0 = t0 - s[0]
    aclip, araw = s[4], s[5]
    if aclip != "REF":
        araw += d0
    else:
        araw = t0
    out.append([t0, t1, s[2], s[3] + d0, aclip, araw])

# --- split long segs at interior beats (on-beat cuts, min sub-seg 0.34 s) ---
final, pool_i = [], 0
for s in out:
    t0, t1 = s[0], s[1]
    if t1 - t0 <= 1.35:
        final.append(s); continue
    cuts = [b for b in beats if t0 + 0.42 < b < t1 - 0.42]
    # thin: keep cuts at least 0.34 s apart
    th = []
    for b in cuts:
        if not th or b - th[-1] >= 0.34:
            th.append(b)
    edges = [t0] + th + [t1]
    for a, b in zip(edges[:-1], edges[1:]):
        d = b - a
        if s[4] == "REF" and t0 < 36.0:
            vc, vr = POOL[pool_i % len(POOL)]; pool_i += 1
            final.append([a, b, vc, vr, "REF", round(a, 4)])
        else:
            da = a - t0
            ac = s[5] + da if s[4] != "REF" else round(a, 4)
            final.append([a, b, s[2], s[3] + da, s[4], ac])
final.sort(key=lambda s: s[0])

with open(f"{BASE}/segs_auto.py", "w") as f:
    f.write("# beat_sync — (t0, t1, vid_clip, vid_raw, aud_clip, aud_raw)\nSEGS = [\n")
    for s in final:
        f.write(f"    ({s[0]}, {s[1]}, \"{s[2]}\", {round(s[3], 4)}, \"{s[4]}\", {round(s[5], 4)}),\n")
    f.write("]\n")
print(f"segs: {len(SEGS)} -> {len(final)} (on-beat)")
