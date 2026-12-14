# Clip Fetcher

Downloads a raw clip (YouTube, TikTok, and anything else yt-dlp supports) on a
GitHub Actions runner — which has open internet — and delivers it to Dropbox
`/RAW-CLIPS/`, so the video team can rebuild content from raw footage without
manual screen-recording.

## How to trigger

GitHub CLI (from this repo):

```bash
gh workflow run fetch-clip.yml -f url="https://youtube.com/shorts/XXXXXXXXXXX"
gh workflow run fetch-clip.yml -f url="https://youtube.com/watch?v=YYYYYYYYYYY" -f range="1:23:00-1:35:00"
```

Or: GitHub → Actions → **Fetch clip** → **Run workflow**.

Optional inputs:

| Input | Default | Meaning |
|---|---|---|
| `url` | — | Video URL (required) |
| `folder` | `/RAW-CLIPS` | Dropbox destination folder |
| `max_height` | `1080` | Max video height |
| `range` | *(full video)* | Source range, e.g. `1:23:00-1:35:00` — use this to grab one segment out of a long stream VOD |

## Delivery

1. **Run artifact** (`raw-clip`) — always produced, kept 7 days. Download with
   `gh run download <run-id> -n raw-clip`.
2. **Dropbox** — automatic when the `DROPBOX_ACCESS_TOKEN` secret is set.

## One-time setup (Dropbox delivery)

1. Go to <https://www.dropbox.com/developers/apps> → **Create app** →
   *Scoped access* → *Full Dropbox* (or *App folder*), name it e.g. `clip-fetcher`.
2. Under **Permissions**, enable `files.content.write` and `files.content.read`,
   then submit.
3. On the **Settings** tab, click **Generate** under *Generated access token*.
4. In this repo: **Settings → Secrets and variables → Actions →
   New repository secret** — name `DROPBOX_ACCESS_TOKEN`, paste the token.

Keep the token out of code and chat; revoke it from the Dropbox console any time.

## Notes

- Output is always MP4 (≤ `max_height`).
- `meta.txt` (title, uploader, duration, source) is delivered next to the video.
- Age-gated or private videos may require a cookies file and are not supported yet.
