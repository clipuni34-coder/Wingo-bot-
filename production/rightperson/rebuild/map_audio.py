#!/usr/bin/env python3
"""map_audio.py v2 — align REFERENCE speech to raw clips via band-energy
cross-correlation + Viterbi path (continuity-aware). Emits segs_auto.py whose
segments play contiguous raw audio 1:1 with the reference (= captions align)."""
import subprocess, numpy as np

FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
BASE = "production/rightperson/rebuild"
SR = 16000

def wav(path, tag):
    out = f"/tmp/{tag}.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), out], check=True)
    import wave
    w = wave.open(out)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return x

def feats(x, nfft=512, hop=160, bands=8):
    nf = 1 + (len(x) - nfft) // hop
    idx = np.arange(nfft)[None, :] + hop * np.arange(nf)[:, None]
    frames = x[idx] * np.hanning(nfft)[None, :]
    S = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    edges = np.linspace(0, S.shape[1], bands + 1).astype(int)
    F = np.stack([S[:, edges[i]:edges[i+1]].mean(axis=1) for i in range(bands)], axis=1)
    return np.log(F + 1e-8)

def znorm(a):
    m = a.mean(axis=0, keepdims=True); s = a.std(axis=0, keepdims=True) + 1e-6
    return (a - m) / s

ref = wav(f"{BASE}/REFERENCE.mp4", "ref")
clips = {
    "A": wav(f"{BASE}/raw/7392304618337848608.mp4", "ra"),
    "B": wav(f"{BASE}/raw/7392301222708956462.mp4", "rb"),
    "C": wav(f"{BASE}/raw/7392285281602309408.mp4", "rc"),
}
Fr = feats(ref)
Fc = {k: feats(v) for k, v in clips.items()}

WIN = 150   # 1.5 s
HOP = 12    # 0.125 s
PRE = {}
for k, F in Fc.items():
    T = len(F); N = T + WIN
    Ff = np.fft.rfft(F, n=N, axis=0)
    cs = np.concatenate([np.zeros((1, F.shape[1])), np.cumsum(F * F, axis=0)], axis=0)
    en = cs[WIN:] - cs[:-WIN]
    PRE[k] = (Ff, en, T, N)

CK = list(Fc.keys())
def scores_at(t0f):
    rw = Fr[t0f:t0f+WIN]
    if len(rw) < WIN: return None
    rw = znorm(rw)
    out = {}
    for k, (Ff, en, T, N) in PRE.items():
        Wf = np.fft.rfft(rw, n=N, axis=0)
        c = np.fft.irfft(Ff * np.conj(Wf), n=N, axis=0)[:T-WIN+1]
        sc = (c / np.sqrt(en + 1e-6)).mean(axis=1)
        i = int(np.argmax(sc))
        out[k] = (float(sc[i]), i)
    return out

slots = []  # (t_ref, {clip: (score, raw_frame)})
t0f = 0
while t0f + WIN <= len(Fr):
    slots.append((t0f / 100.0, scores_at(t0f)))
    t0f += HOP
print(f"{len(slots)} slots")

# Viterbi: state = clip; continuity cost on raw advance
SWITCH = 0.9
W = 1.2
K = len(slots)
prev = {c: (-slots[0][1][c][0], None) for c in CK}
back = []
for k in range(1, K):
    t0, sc = slots[k]
    tp, scp = slots[k-1]
    cur = {}; bk = {}
    for c in CK:
        s_raw = sc[c][1]
        best = None
        for pc in CK:
            p_raw = scp[pc][1]
            adv = (s_raw - p_raw) / 100.0
            dt = t0 - tp
            if pc == c:
                cost = W * min(abs(adv - dt), 1.5)
            else:
                cost = SWITCH + W * min(abs(adv - dt), 1.5)
            v = prev[pc][0] - sc[c][0] + cost
            if best is None or v < best[0]:
                best = (v, pc)
        cur[c] = (best[0], s_raw); bk[c] = best[1]
    prev = cur; back.append(bk)
path = []
end_c = min(prev, key=lambda c: prev[c][0])
path.append(end_c)
for bk in reversed(back):
    path.append(bk[path[-1]])
path.reverse()

print("t_ref clip raw score")
for k, (t, sc) in enumerate(slots):
    c = path[k]
    print(f"{t:5.2f} {c} {sc[c][1]/100.0:6.2f} {sc[c][0]:.2f}")

# majority filter (window 5) to kill isolated clip flips / slivers
path_s = []
for k in range(K):
    vals = path[max(0, k-2): min(K, k+3)]
    path_s.append(max(set(vals), key=vals.count))
path = path_s

# recompute raw per slot for the smoothed clip choice
raws = [slots[k][1][path[k]][1] / 100.0 for k in range(K)]

# offset-median smoothing: raw progress should be ~1:1 within a run
DT = HOP / 100.0
raws2 = []
for k in range(K):
    offs = [raws[j] - j * DT for j in range(max(0, k-2), min(K, k+3))]
    offs.sort()
    raws2.append(offs[len(offs) // 2] + k * DT)
raws = raws2

# segs = runs covering EVERY slot exactly once; split on clip change or raw jump
segs = []
run = None
for k in range(K):
    t = slots[k][0]; c = path[k]; raw = raws[k]
    if run and run["clip"] == c and abs((raw - run["rlast"]) - (t - run["tlast"])) < 0.12:
        run["t1"] = t + DT
        run["rlast"] = raw; run["tlast"] = t
    else:
        if run: segs.append(run)
        run = {"t0": t, "t1": t + DT, "clip": c, "r0": raw, "rlast": raw, "tlast": t}
if run: segs.append(run)

# absorb sub-0.3s slivers into the previous run
merged = []
for s in segs:
    if merged and (s["t1"] - s["t0"]) < 0.3:
        merged[-1]["t1"] = s["t1"]
    else:
        merged.append(s)
segs = merged

# trim / clamp to ref duration
REF_DUR = 43.9256
clean = []
for s in segs:
    if s["t1"] > REF_DUR: s["t1"] = REF_DUR
    if s["t1"] - s["t0"] >= 0.12:
        clean.append((round(s["t0"], 3), round(s["t1"], 3), s["clip"], round(s["r0"], 2)))
# close small coverage gaps: extend previous seg's end to the next start
for i in range(len(clean) - 1):
    if clean[i][1] < clean[i+1][0]:
        t0, t1, c, r = clean[i]
        clean[i] = (t0, clean[i+1][0], c, r)
if clean and clean[-1][1] < REF_DUR:
    t0, t1, c, r = clean[-1]
    clean[-1] = (t0, REF_DUR, c, r)
print("\n== SEGS ==")
for s in clean:
    print(s)

with open(f"{BASE}/segs_auto.py", "w") as f:
    f.write("# auto-generated by map_audio.py v2 — (t0, t1, clip, raw_t)\nSEGS = [\n")
    for s in clean:
        f.write(f"    ({s[0]}, {s[1]}, \"{s[2]}\", {s[3]}),\n")
    f.write("]\n")
print("wrote segs_auto.py")
