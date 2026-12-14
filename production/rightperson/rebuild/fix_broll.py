#!/usr/bin/env python3
"""fix_broll.py — remove repeated frames from reference-audio b-roll runs.
Re-lays every run of consecutive REF-audio segs on the SAME video clip
contiguously from the run's first source position, wrapping to the clip's
start when the run would run past the end. Matched segs are left untouched.
Writes segs_auto.py back."""
import importlib.util, os, subprocess

BASE = "production/rightperson/rebuild"
FFPROBE = "production/tools/node_modules/@ffprobe-installer/linux-x64/ffprobe"
SRCS = {
    "A": f"{BASE}/raw/7392304618337848608.mp4",
    "B": f"{BASE}/raw/7392301222708956462.mp4",
    "C": f"{BASE}/raw/7392285281602309408.mp4",
}

spec = importlib.util.spec_from_file_location("segs", f"{BASE}/segs_auto.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SEGS = [list(s) for s in m.SEGS]

CD = {}
def cdur(clip):
    if clip not in CD:
        CD[clip] = float(subprocess.getoutput(
            f"{FFPROBE} -v error -show_entries format=duration -of default=nw=1:nk=1 '{SRCS[clip]}'"
        ).strip() or 0)
    return CD[clip]

i = 0
while i < len(SEGS):
    if SEGS[i][4] != "REF":
        i += 1
        continue
    j = i
    while j + 1 < len(SEGS) and SEGS[j + 1][4] == "REF" and SEGS[j + 1][2] == SEGS[i][2]:
        j += 1
    clip = SEGS[i][2]
    cd = cdur(clip)
    pos = SEGS[i][3]
    for k in range(i, j + 1):
        d = SEGS[k][1] - SEGS[k][0]
        if pos + d > cd - 0.15:
            pos = 0.5  # wrap b-roll to the clip's start, never repeat frames
        SEGS[k][3] = round(pos, 4)
        pos += d
        print(f"seg {k}: {SEGS[k][0]:5.2f}-{SEGS[k][1]:5.2f} {clip}@{SEGS[k][3]:6.2f}")
    i = j + 1

with open(f"{BASE}/segs_auto.py", "w") as f:
    f.write("# fix_broll — (t0, t1, vid_clip, vid_raw, aud_clip, aud_raw)\nSEGS = [\n")
    for s in SEGS:
        f.write(f"    ({s[0]}, {s[1]}, \"{s[2]}\", {s[3]}, \"{s[4]}\", {s[5]}),\n")
    f.write("]\n")
print("segs_auto.py rewritten (b-roll de-duplicated)")
