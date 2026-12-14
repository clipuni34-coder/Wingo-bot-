#!/usr/bin/env python3
"""global_fix.py — final seg pass.
For each seg: keep local fine match (score>=0.35), else GLOBAL search across ALL
fetched clips (raw + deliveries) with sample-level normalized xcorr. Emits
segs_auto.py as (t0, t1, vid_clip, vid_raw, aud_clip, aud_raw) with clean crops
for A/B/C and audio-only sources for the rest."""
import subprocess, numpy as np, glob, os, importlib.util

FF = "production/tools/node_modules/@ffmpeg-installer/linux-x64/ffmpeg"
FFPROBE = "production/tools/node_modules/@ffprobe-installer/linux-x64/ffprobe"
BASE = "production/rightperson/rebuild"
SR = 16000
CLEAN = {"A", "B", "C"}

SRCMAP = {
    "A": f"{BASE}/raw/7392304618337848608.mp4",
    "B": f"{BASE}/raw/7392301222708956462.mp4",
    "C": f"{BASE}/raw/7392285281602309408.mp4",
}
def probe_dur(p):
    try:
        out = subprocess.check_output([
            "production/tools/node_modules/@ffprobe-installer/linux-x64/ffprobe",
            "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip()
        return float(out)
    except Exception:
        return -1.0

# extra audio sources (index from 1) — deliveries may carry the original audio
for i, p in enumerate(sorted(glob.glob("tools/clip-fetcher/fetched/*/*.mp4"))):
    bn = os.path.basename(p)
    if "c_luid" in bn or bn.startswith("7648342966158789919"):
        continue  # the reference edit itself (and its fuller re-upload) — self-match
    if abs(probe_dur(p) - 43.9256) < 0.5:
        continue  # reference-copy: would self-match at ~0.98
    if not any(bn == os.path.basename(v) for v in SRCMAP.values()):
        SRCMAP[f"D{i}"] = p

def wav(path, tag):
    out = f"/tmp/gf_{tag}.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), out], check=True)
    import wave
    w = wave.open(out)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return x

AUD = {}
for k, p in SRCMAP.items():
    try:
        AUD[k] = wav(p, k)
    except Exception as e:
        print("skip", k, e)

ref = wav(f"{BASE}/REFERENCE.mp4", "ref")

def xcorr_best(rs, xs, r0=None, span=1.2):
    """normalized xcorr of rs over xs with silence rejection. Returns (score, r0)."""
    aa = rs - rs.mean(); na = np.sqrt((aa * aa).sum()) + 1e-6
    if r0 is not None:
        a = int(max(0, (r0 - span) * SR)); b = int(min(len(xs), (r0 + len(rs) / SR + span) * SR))
    else:
        a, b = 0, len(xs)
    if b - a < len(rs) + 100:
        return -1.0, (r0 if r0 is not None else 0.0)
    seg = xs[a:b]; sw = seg - seg.mean()
    n = 1 << (len(seg) + len(rs) - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(sw, n) * np.conj(np.fft.rfft(aa, n)), n)[:len(seg) - len(rs) + 1]
    cs = np.concatenate([[0.0], np.cumsum(sw * sw)])
    en2 = cs[len(rs):] - cs[:-len(rs)]
    floor = 0.15 * np.median(en2) + 1e-4
    sc = np.where(en2 > floor, c / (np.sqrt(en2 + 1e-12) * na), -2.0)
    sc = np.clip(sc, -1.0, 1.0)
    p = int(np.argmax(sc))
    return float(sc[p]), (a + p) / SR

spec = importlib.util.spec_from_file_location("s", f"{BASE}/segs_auto.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SEGS = []
for s in m.SEGS:
    SEGS.append((s[0], s[1], s[4], s[5]) if len(s) == 6 else tuple(s))

out = []
prev = None
print("seg                       local  ->  result")
CDUR = {}
def cdur(path):
    if path not in CDUR:
        try:
            CDUR[path] = float(subprocess.getoutput(
                f"{FFPROBE} -v error -show_entries format=duration -of default=nw=1:nk=1 '{path}'"
            ).strip() or 0)
        except Exception:
            CDUR[path] = 0.0
    return CDUR[path]

for t0, t1, clip, r0 in SEGS:
    dur = round(t1 - t0, 4)
    rs = ref[int(t0 * SR): int(t1 * SR)]
    if len(rs) < 200:
        item = (t0, t1, clip, r0, clip, r0)
        out.append(item); prev = item; continue
    sc, nr = xcorr_best(rs, AUD[clip], r0) if clip in AUD else (-1.0, r0)
    used = clip; ar = nr if sc >= 0.35 else r0
    if sc >= 0.35:
        print(f"({t0:5.2f},{t1:5.2f},{clip},{r0:6.2f}) local {sc:.2f} -> {used},{ar:6.2f}")
    else:
        best = (sc, clip, nr)
        for k, xs in AUD.items():
            if k == clip or k not in CLEAN:
                continue  # only the clean footage clips are trustworthy audio sources
            s2, r2 = xcorr_best(rs, xs)
            if s2 > best[0]:
                best = (s2, k, r2)
        sc2, k2, r2 = best
        if sc2 >= 0.35:
            used = k2; ar = r2
            print(f"({t0:5.2f},{t1:5.2f},{clip},{r0:6.2f}) local {sc:.2f} -> GLOBAL {k2},{r2:6.2f} ({sc2:.2f})")
        else:
            # nothing believable in any raw clip: keep video flowing, use the
            # reference audio for this span (captions match by definition)
            if prev is not None:
                pv0, pc, pr = prev[0], prev[2], prev[3]
                vraw = pr + (t0 - pv0)
                cd = cdur(SRCMAP[pc]) if pc in SRCMAP else 0
                if cd and vraw + (t1 - t0) > cd - 0.3:
                    vraw = max(0.5, cd - (t1 - t0) - 0.3)  # wrap b-roll near clip end
                item = (t0, t1, pc, vraw, "REF", t0)
                out.append(item); prev = item
                print(f"({t0:5.2f},{t1:5.2f},{clip},{r0:6.2f}) local {sc:.2f} global {sc2:.2f} -> REF-audio + {pc} video")
                continue
            ar = r0
            print(f"({t0:5.2f},{t1:5.2f},{clip},{r0:6.2f}) local {sc:.2f} global {sc2:.2f} -> KEEP (weak)")
    # video: follow audio if audio is clean footage; else keep original video seg
    if used in CLEAN:
        item = (t0, t1, used, ar, used, ar)
    else:
        item = (t0, t1, clip, r0, used, ar)
    out.append(item); prev = item

with open(f"{BASE}/segs_auto.py", "w") as f:
    f.write("# global_fix — (t0, t1, vid_clip, vid_raw, aud_clip, aud_raw)\nSEGS = [\n")
    for s in out:
        f.write(f"    ({s[0]}, {s[1]}, \"{s[2]}\", {s[3]}, \"{s[4]}\", {s[5]}),\n")
    f.write("]\n")
print("wrote segs_auto.py (6-tuple)")
