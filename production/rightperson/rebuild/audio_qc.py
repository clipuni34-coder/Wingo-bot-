#!/usr/bin/env python3
"""audio_qc.py — verify the FINAL render's speech timeline matches the reference
(for each 1s ref window, best match in final within +-0.5s: score + lag)."""
import subprocess, numpy as np, sys

FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
BASE = "production/rightperson/rebuild"
SR = 16000
FINAL = sys.argv[1] if len(sys.argv) > 1 else f"{BASE}/NoContext-RIGHT-PERSON-TIKTOK-CUT-V2.mp4"

def wav(path, tag):
    out = f"/tmp/qc_{tag}.wav"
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

ref = feats(wav(f"{BASE}/REFERENCE.mp4", "ref"))
fin = feats(wav(FINAL, "fin"))

WIN = 100   # 1.0 s
HOP = 50    # 0.5 s
LAG = 50    # +-0.5 s search
rows = []
for t0f in range(0, len(ref) - WIN, HOP):
    rw = znorm(ref[t0f:t0f+WIN])
    best = (-2, 0)
    for lag in range(-LAG, LAG + 1, 2):
        s = t0f + lag
        if s < 0 or s + WIN > len(fin): continue
        fw = fin[s:s+WIN]
        num = (rw * znorm(fw)).mean()
        if num > best[0]:
            best = (float(num), lag * 10)
    rows.append((t0f / 100.0, best[0], best[1]))

print("t_ref  score  lag_ms")
weak = 0
for t, s, l in rows:
    flag = "" if s > 0.45 and abs(l) <= 200 else "  <-- CHECK"
    if flag: weak += 1
    print(f"{t:5.1f}  {s:5.2f}  {l:+5d}{flag}")
ok = [r for r in rows if r[1] > 0.45]
print(f"\nwindows: {len(rows)}, good(>0.45): {len(ok)}, mean score: {np.mean([r[1] for r in rows]):.2f}, mean |lag| good: {np.mean([abs(r[2]) for r in ok]) if ok else 0:.0f} ms, weak: {weak}")
