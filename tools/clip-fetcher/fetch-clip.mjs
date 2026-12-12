#!/usr/bin/env node
/**
 * Clip Fetcher — downloads a clip (YouTube, TikTok, ...) via yt-dlp and
 * delivers it to Dropbox /RAW-CLIPS/ when DROPBOX_ACCESS_TOKEN is set.
 * The workflow also keeps everything in out/ as a run artifact, including
 * diag.log (all yt-dlp output) so failures are always diagnosable.
 *
 * Usage:
 *   node tools/clip-fetcher/fetch-clip.mjs <url> [dropbox_folder] [max_height] [range]
 */
import { spawnSync, execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, writeFileSync, statSync, appendFileSync } from "node:fs";
import { join, basename } from "node:path";
import process from "node:process";

const [, , rawUrl, dropboxFolderArg, maxHeightArg, rangeArg] = process.argv;
if (!rawUrl) {
  console.error("usage: fetch-clip.mjs <url> [dropbox_folder] [max_height] [range]");
  process.exit(2);
}

const folder = (dropboxFolderArg || "/RAW-CLIPS").replace(/\/+$/, "") || "/RAW-CLIPS";
const maxHeight = Number(maxHeightArg || 1080) || 1080;
const range = (rangeArg || "").trim();
const outDir = "out";
mkdirSync(outDir, { recursive: true });
const diagPath = join(outDir, "diag.txt");
function diag(msg) {
  appendFileSync(diagPath, msg + "\n");
  console.log(msg);
}
diag(`[diag] ${new Date().toISOString()} url=${rawUrl} folder=${folder} max_height=${maxHeight} range=${range || "full"}`);

// ---- list mode: dump a profile/video index as JSON (for picking exact clips) --
const mode = process.argv[5] || "download";
if (mode === "list") {
  const res = spawnSync("yt-dlp", ["--flat-playlist", "--dump-single-json", rawUrl], {
    encoding: "utf8",
    timeout: 240000,
    maxBuffer: 64 * 1024 * 1024,
  });
  writeFileSync(join(outDir, `playlist-${Date.now()}.json`), res.stdout || "{}");
  diag(`[list] exit=${res.status} bytes=${(res.stdout || "").length}`);
  process.exit(res.status === 0 ? 0 : 1);
}

// ---- 1. Download with yt-dlp (with client fallbacks for bot checks) ---------
// TikTok profile/tag URLs: grab a few recent clips instead of failing on "not a video"
const isTikTokProfile = /tiktok\.com\/@[^/]+\/?$/.test(rawUrl) || /tiktok\.com\/(tag|discover)\//.test(rawUrl);
const baseArgs = [];
if (isTikTokProfile) {
  baseArgs.push("--playlist-items", "1:3", "--max-downloads", "3");
} else {
  baseArgs.push("--no-playlist");
}
baseArgs.push(
  "-f", `bv*[height<=${maxHeight}]+ba/b[height<=${maxHeight}]/b`,
  "--merge-output-format", "mp4",
  "--write-info-json",
  "--no-warnings",
  "--retries", "2",
  "--fragment-retries", "2",
  "--file-access-retries", "2",
  "--socket-timeout", "20",
  "-o", join(outDir, "%(id)s.%(ext)s"),
);
if (range) baseArgs.push("--download-sections", `*${range}`, "--force-keyframes-at-cuts");

const attempts = [
  { label: "youtube:android_vr", extra: ["--extractor-args", "youtube:player_client=android_vr"] },
  { label: "default", extra: [] },
  { label: "youtube:tv", extra: ["--extractor-args", "youtube:player_client=tv"] },
  { label: "youtube:web_embedded", extra: ["--extractor-args", "youtube:player_client=web_embedded"] },
];

let downloaded = false;
for (const attempt of attempts) {
  const args = [...baseArgs, ...attempt.extra, rawUrl];
  diag(`[diag] attempt "${attempt.label}": yt-dlp ${args.join(" ")}`);
  const res = spawnSync("yt-dlp", args, { encoding: "utf8", timeout: 240000 });
  const output = `${res.stdout || ""}${res.stderr || ""}`;
  diag(`[diag] attempt "${attempt.label}" exit=${res.status}\n${output.slice(-2500)}`);
  const mp4Now = readdirSync(outDir).find((f) => f.endsWith(".mp4"));
  if (mp4Now) {
    downloaded = true;
    diag(`[diag] attempt "${attempt.label}" SUCCEEDED`);
    break;
  }
}

const files = readdirSync(outDir);
const mp4 = files.find((f) => f.endsWith(".mp4"));
if (!downloaded || !mp4) {
  diag("[fetch] ERROR: yt-dlp produced no mp4 (see diag.log above for the exact yt-dlp errors)");
  writeFileSync(join(outDir, "meta.txt"), `source: ${rawUrl}\nstatus: FAILED\nfetched: ${new Date().toISOString()}\n`);
  process.exit(1);
}
const mp4Path = join(outDir, mp4);
const size = statSync(mp4Path).size;

// ---- 2. Metadata sidecar ----------------------------------------------------
let title = basename(mp4);
let uploader = "";
let duration = "";
const infoFile = files.find((f) => f.endsWith(".info.json"));
if (infoFile) {
  try {
    const info = JSON.parse(readFileSync(join(outDir, infoFile), "utf8"));
    title = info.title || title;
    uploader = info.uploader || info.channel || "";
    duration = info.duration != null ? String(info.duration) : "";
  } catch {
    /* metadata is best-effort */
  }
}
writeFileSync(
  join(outDir, "meta.txt"),
  `title: ${title}\nuploader: ${uploader}\nduration: ${duration}\n` +
    `source: ${rawUrl}\nrange: ${range || "full"}\nfetched: ${new Date().toISOString()}\n`
);
diag(`[fetch] downloaded ${mp4} (${size} bytes) — "${title}"`);

// ---- 3. Deliver to Dropbox (optional) ---------------------------------------
const token = (process.env.DROPBOX_ACCESS_TOKEN || "").trim();
if (!token) {
  diag("[dropbox] DROPBOX_ACCESS_TOKEN not set — skipping Dropbox delivery (artifact still available).");
  process.exit(0);
}

const UPLOAD_SIMPLE = "https://content.dropboxapi.com/2/files/upload";
const SESSION_START = "https://content.dropboxapi.com/2/files/upload_session/start";
const SESSION_APPEND = "https://content.dropboxapi.com/2/files/upload_session/append_v2";
const SESSION_FINISH = "https://content.dropboxapi.com/2/files/upload_session/finish";
const CHUNK = 8 * 1024 * 1024;

function authHeaders(arg) {
  return {
    Authorization: `Bearer ${token}`,
    "Dropbox-API-Arg": JSON.stringify(arg),
    "Content-Type": "application/octet-stream",
  };
}

async function dropboxSimple(path, buf) {
  const res = await fetch(UPLOAD_SIMPLE, {
    method: "POST",
    headers: authHeaders({ path, mode: "add", autorename: true, mute: true }),
    body: buf,
  });
  if (!res.ok) throw new Error(`dropbox upload ${res.status}: ${await res.text()}`);
  return res.json();
}

async function dropboxSession(path, buf) {
  let offset = 0;
  let sessionId = null;
  {
    const chunk = buf.subarray(0, CHUNK);
    const res = await fetch(SESSION_START, {
      method: "POST",
      headers: authHeaders({ close: false }),
      body: chunk,
    });
    if (!res.ok) throw new Error(`session start ${res.status}: ${await res.text()}`);
    sessionId = (await res.json()).session_id;
    offset = chunk.length;
  }
  while (offset < buf.length) {
    const chunk = buf.subarray(offset, Math.min(offset + CHUNK, buf.length));
    const last = offset + chunk.length >= buf.length;
    const arg = last
      ? {
          cursor: { session_id: sessionId, offset },
          close: true,
          commit: { path, mode: "add", autorename: true, mute: true },
        }
      : { cursor: { session_id: sessionId, offset }, close: false };
    const res = await fetch(last ? SESSION_FINISH : SESSION_APPEND, {
      method: "POST",
      headers: authHeaders(arg),
      body: chunk,
    });
    if (!res.ok) throw new Error(`session append ${res.status}: ${await res.text()}`);
    offset += chunk.length;
  }
}

try {
  for (const name of [mp4, "meta.txt"]) {
    const buf = readFileSync(join(outDir, name));
    const dest = `${folder}/${name}`;
    const result =
      buf.length <= 100 * 1024 * 1024 ? await dropboxSimple(dest, buf) : await dropboxSession(dest, buf);
    diag(`[dropbox] delivered ${result.path_display} (${result.size} bytes)`);
  }
} catch (err) {
  diag(`[dropbox] delivery failed (artifact still available): ${err.message}`);
}
