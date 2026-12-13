#!/usr/bin/env python3
"""refine_segs.py — sample-precision fine alignment of segs_auto.py.
For each seg, slide its ref-audio slice over the raw clip (+-1.2s) and re-anchor
raw start to the true peak. Rewrites segs_auto.py in place (with _refined flag)."""
import subprocess, numpy as np, importlib.util, re

FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
BASE = "production/rightperson/rebuild"
SR = 16000

def wav(path, tag):
    out = f"/tmp/rf2_{tag}.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), out], check=True)
    import wave
    w = wave.open(out)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return x

ref = wav(f"{BASE}/REFERENCE.mp4", "ref")
raw = {
    "A": wav(f"{BASE}/raw/7392304618337848608.mp4", "ra"),
    "B": wav(f"{BASE}/raw/7392301222708956462.mp4", "rb"),
    "C": wav(f"{BASE}/raw/7392285281602309408.mp4", "rc"),
}

spec = importlib.util.spec_from_file_location("s", f"{BASE}/segs_auto.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SEGS = m.SEGS

def fine_match(rs, xs, r0, dur):
    """ref slice rs vs raw xs: best sample offset near r0 (+-1.2s). returns (new_r0, score)."""
    rng = int(1.2 * SR)
    a = int(max(0, (r0 - 1.2) * SR))
    b = int(min(len(xs), (r0 + dur + 1.2) * SR))
    if b - a < len(rs) + 100:
        return r0, -1.0
    seg = xs[a:b]
    rw = rs - rs.mean()
    sw = seg - seg.mean()
    n = len(seg) + len(rw)
    N = 1 << (n - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(sw, N) * np.conj(np.fft.rfft(rw, N)), N)[:len(seg) - len(rw) + 1]
    cs = np.concatenate([[0.0], np.cumsum(sw * sw)])
    en = cs[len(rw):] - cs[:-len(rw)]
    sc = c / (np.sqrt(en + 1e-6) * (np.sqrt((rw * rw).sum()) + 1e-6))
    p = int(np.argmax(sc))
    return (a + p) / SR, float(sc[p])

out = []
print("seg                       ->  new_raw  score")
for t0, t1, clip, r0 in SEGS:
    dur = round(t1 - t0, 4)
    rs = ref[int(t0 * SR): int(t1 * SR)]
    if len(rs) < 100:
        out.append((t0, t1, clip, r0)); continue
    nr, sc = fine_match(rs, raw[clip], r0, dur)
    if sc < 0.30:
        nr = r0  # keep coarse
    out.append((t0, t1, clip, round(nr, 2)))
    print(f"({t0:5.2f},{t1:5.2f},{clip},{r0:6.2f}) -> {nr:6.2f}  {sc:.2f}")

with open(f"{BASE}/segs_auto.py", "w") as f:
    f.write("# auto map_audio + refine_segs (sample-precise) — (t0, t1, clip, raw_t)\nSEGS = [\n")
    for s in out:
        f.write(f"    ({s[0]}, {s[1]}, \"{s[2]}\", {s[3]}),\n")
    f.write("]\n")
print("wrote segs_auto.py (refined)")
