# Replication Runbook — "own cut" recreation pipeline

When the user brings a new video (the "original"), reproduce it as an own cut:
identical beat schedule/timing, text IDENTICAL with the spoken speech at the
same time, same text animation/look, NO third-party watermark/logo.

## Inputs needed
- The original video (link via clip-fetcher, or a file). It is the timing/speech
  reference AND the look ground truth (text style, washes, animations).
- Raw/source clips of the same scene if they exist (clip-fetcher hunts for
  them). If no clean raw clips exist, say so honestly before building — the
  hybrid audio leans on raws for originality.

## Pipeline (all under production/rightperson/rebuild/ for this template)
1. `tools/clip-fetcher/fetch-clip.mjs` — pull the original + candidate raws.
   Blocklist the original and its re-uploads from audio matching (they
   self-match ~0.98 and lie about alignment).
2. `map_audio.py` — Viterbi over band-energy features: reference audio ↔ each
   raw clip → timeline segs covering 0..duration.
3. `refine_segs.py` — sample-level fine match per seg (accept fine ≥ 0.35).
4. `global_fix.py` — global re-search across CLEAN clips only (no delivery/
   reaction clips = coincidence matches); weak spans → "REF" sentinel audio
   (reference audio) + b-roll video continuation; clamp/wrap b-roll at clip
   ends (see `fix_broll.py`).
5. `build_v12_tiktok.py` — 720×960 3:4, 30fps, clean crops (remove burned
   captions/stickers), text engine (Anton, word pops = speech schedule, thick
   outline + shadow, washes, stickers, brandbar), audio = raw speech over a
   ducked continuous reference music bed (18% under raw speech), 40ms fades,
   DC removal, peak ≤ -1 dB.
6. `fix_broll.py` — de-duplicate b-roll runs (wrap, never repeat frames).
7. `audio_qc.py` — GATE: mean score > 0.7 vs reference, lag ≈ 0 at every
   caption pop. Plus click detector (seams below natural peaks) + frame sheets.

## Deliverables per video
- Video + cover (cover = actual frame of FINAL render, distinctive moment).
- Title/description/pinned comment: mirror the original's meaning but reworded
  (flag-safe: different wording/emoji/hashtag order; trend phrases are fine).
- Dropbox upload → temporary links (~4h) → short delivery message.

## Hard rules
- Speech/text: captions word-identical with speech, popping at the word's time.
- NEVER concat separately AAC-encoded segs (accumulated priming = drift).
  Build audio sample-exact in numpy; single AAC at final mux only.
- No blur margins, no translucent plates, no designed covers, no third-party
  watermark/logo in any deliverable.
- xcorr needs silence rejection + score clamp (silent windows explode to 86+).
- Commit + PUSH immediately after each working state (unpushed dies in resets).
