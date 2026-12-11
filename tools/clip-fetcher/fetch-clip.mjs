#!/usr/bin/env node
/**
 * Clip Fetcher — downloads a clip (YouTube, TikTok, ...) via yt-dlp and
 * delivers it to Dropbox /RAW-CLIPS/ when DROPBOX_ACCESS_TOKEN is set.
 * The GitHub Actions workflow (fetch-clip.yml) also keeps the file as a run
 * artifact, so delivery works even before the Dropbox secret is configured.
 *
 * Usage:
 *   node tools/clip-fetcher/fetch-clip.mjs <url> [dropbox_folder] [max_height] [range]
 *
 *   dropbox_folder  default /RAW-CLIPS
 *   max_height      default 1080
 *   range           optional source range, e.g. "1:23:00-1:35:00"
 *
 * Env:
 *   DROPBOX_ACCESS_TOKEN  optional; enables direct Dropbox delivery
 */
import { execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, writeFileSync, statSync } from "node:fs";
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

// ---- 1. Download with yt-dlp -------------------------------------------------
const dlArgs = [
  "--no-playlist",
  "-f", `bv*[height<=${maxHeight}]+ba/b[height<=${maxHeight}]/b`,
  "--merge-output-format", "mp4",
  "--write-info-json",
  "-o", join(outDir, "%(id)s.%(ext)s"),
];
if (range) {
  dlArgs.push("--download-sections", `*${range}`, "--force-keyframes-at-cuts");
}
dlArgs.push(rawUrl);

console.log(`[fetch] yt-dlp ${dlArgs.join(" ")}`);
execFileSync("yt-dlp", dlArgs, { stdio: "inherit" });

const files = readdirSync(outDir);
const mp4 = files.find((f) => f.endsWith(".mp4"));
if (!mp4) {
  console.error("[fetch] ERROR: yt-dlp produced no mp4");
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
const metaText =
  `title: ${title}\nuploader: ${uploader}\nduration: ${duration}\n` +
  `source: ${rawUrl}\nrange: ${range || "full"}\nfetched: ${new Date().toISOString()}\n`;
writeFileSync(join(outDir, "meta.txt"), metaText);
console.log(`[fetch] downloaded ${mp4} (${size} bytes) — "${title}"`);

// ---- 3. Deliver to Dropbox (optional) ---------------------------------------
const token = (process.env.DROPBOX_ACCESS_TOKEN || "").trim();
if (!token) {
  console.log("[dropbox] DROPBOX_ACCESS_TOKEN not set — skipping Dropbox delivery (artifact still available).");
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

async function deliver() {
  for (const name of [mp4, "meta.txt"]) {
    const buf = readFileSync(join(outDir, name));
    const dest = `${folder}/${name}`;
    const result = buf.length <= 100 * 1024 * 1024
      ? await dropboxSimple(dest, buf)
      : await dropboxSession(dest, buf);
    console.log(`[dropbox] delivered ${result.path_display} (${result.size} bytes)`);
  }
}

try {
  await deliver();
} catch (err) {
  console.error(`[dropbox] delivery failed (artifact still available): ${err.message}`);
}
