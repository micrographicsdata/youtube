# Blog-to-YouTube with OpenMontage — local runbook (Windows PC)

Owner policy (Kelvin, 9 Nov 2026): **no more silent slideshows.** Every video is a narrated OpenMontage
motion-graphics explainer (voice: Piper `en_GB-cori-high`, music bed, HyperFrames render) and is
**published immediately as public** (or whatever `state/mode.txt` says). The owner has pre-authorised all
OpenMontage approval gates for these runs; `om_run.py stages` records that as an `approval_policy` decision.

Read `openmontage/OWNER_RULES.md` first. It overrides everything here.

## Paths and tools

- OpenMontage: `C:\Users\User\OpenMontage` (venv `.venv`, Python 3.11). Never use bare `python`.
- This repo: `C:\Users\User\mgd-youtube` (push to `main`; commit as `-c user.name="Micrographics Data" -c user.email="micrographicsdata@gmail.com"`).
- Helper: `$py = "C:\Users\User\OpenMontage\.venv\Scripts\python.exe"; $om = "C:\Users\User\mgd-youtube\openmontage\om_run.py"` then `& $py $om <command>`.
  It fixes PATH itself (ffmpeg, node, npx, piper).
- Connectors: Shopify (Admin GraphQL) and Metricool (blogId `6847926`, timezone `Asia/Singapore`).
- Edit JSON/HTML files with the Write/Edit tools only. Never round-trip files through PowerShell
  `Get-Content`/`Set-Content` (it garbles UTF-8 characters such as · and ✓; `inject` refuses garbled files).

## Each run

**0. Sync.** `git -C C:\Users\User\mgd-youtube pull`.

**A. Record earlier uploads.** Metricool `getScheduledPosts` (last 14 days, `extendedRange` true). For each YouTube post
with status PUBLISHED whose article has no link yet: if it was a narrated upload, `state <article> om_status=done om_video_url=<publicUrl>`;
otherwise set `video_url` and status `done` as before. FAILED posts: report the error, retry once this run.

**B. Find new articles.** Shopify: published articles newer than the newest `published` date in `state/videos.json`
and not already listed (ignore unpublished drafts). For each: `add <handle> <blog-handle> <YYYY-MM-DD>`.
Never include "Latest Awarded Projects" unless it is the only pending item (and then name no clients beyond the article).

**C. Work list.** `worklist` prints this run's items: every new tier-0 article, then 1 never-made pending article, then
3 slideshow redos (oldest first). Do them in that order. Expect ~20 minutes per video.

**D. For each item** (`project_id` = article handle):
1. Read the full article via Shopify `article` body and confirm `https://www.micrographicsdata.com/blogs/<blog>/<article>` returns 200.
2. Write the spec `C:\Users\User\OpenMontage\projects\_specs\<article>.json` (copy the shape of
   `projects\_specs\singapore-cyber-resilience-mandate-2026.json`):
   title ≤ 70 chars ("Singapore" where relevant), 5–7 sections, 150–190 words total, answer-first hook,
   last section = CTA ending "Request a quote at micrographicsdata dot com.". Facts **only from the article** and allowed by
   OWNER_RULES (no prices, grant amounts/percentages, invented stats, superlatives, competitor or maker names; LE-500 is "to ISO 18901").
   `say` maps hard words to phonetics for the voice (e.g. `"FADGI": "FAD-jee"`).
3. `stages <spec>` → `audio <article>` → `edit <article>` (prints section and sentence times).
4. Author `projects\<article>\hyperframes\scenes.json` = `{"styles", "sections", "tweens"}`: one `<section class="clip scene"
   data-track-index="1">` per beat, all ending by the end-card start, every element animated at the global time its sentence is spoken.
   Bespoke motifs for the topic (shapes, icons, diagrams, timelines, checklists) built with CSS/divs. Use the brand classes in
   `openmontage/brand/template.html` (`kicker h1 h2 body card chip pill rule`). Mechanics reference: `openmontage/brand/reference-nhb.html`
   and `C:\Users\User\OpenMontage\projects\singapore-cyber-resilience-mandate-2026\hyperframes\scenes.json`. No static bullet slides.
   HyperFrames rules: timeline tweens only, no `repeat:-1`, animate only opacity/transform/colours, no `<br>` in body text.
5. `inject <article>` then in `projects\<article>\hyperframes`: `npx --yes hyperframes snapshot . --at <one time per scene> --no-end -o ..\review\pre`
   and **look at the contact sheet**. Fix overflow, overlap with the bottom film strip (keep content above y≈940), wrapping, empty scenes; re-inject.
6. `render <article>` — must print `"ok": true` (audio present, loudness ≈ −14 LUFS, motion ratio ≥ 0.35). Look at 2–3 of the printed snapshots.
7. `package <article>` → prints raw URL, chapters and music credit.
8. Metadata in `videos/<article>/`: new article → `metadata.md`; redo → `metadata-narrated.md` (start from the old `metadata.md`; add
   "Replaces silent slideshow: <slideshow_url>"). Answer-first first 150 chars; chapters from `package`; credit third-party sources and the music;
   end with the contact block (+65 6472 7255, sales@micrographicsdata.com, https://www.micrographicsdata.com, 115A Commonwealth Drive #02-16,
   Singapore 149596); exactly 3 hashtags; 8–12 tags.
9. Commit + push the folder, confirm the raw URL returns 200/206.
10. Metricool `createScheduledPost`: network youtube, media = raw URL, text = description, youtubeData {title, type "video",
    privacy = contents of `state/mode.txt`, tags, category "EDUCATION", madeForKids false}, date = 3 minutes from now
    (Asia/Singapore), stagger further videos by 15 minutes, draft false, autoPublish true.
11. State: new/pending → `state <article> status=scheduled-public om_status=scheduled`; redo → `state <article> om_status=scheduled`.
    Step A next run records the link and sets `om_status=done`.
12. Redo only: append `| <date> | <title> | <slideshow_url> | |` to `openmontage/UNLIST.md` (step G unlists it).

**E.** Do step G below, then commit + push `state/videos.json` and `openmontage/UNLIST.md`. Order per run: 0, A, B, C, D, G, E, F.

**G. Captions and unlisting in YouTube Studio (do this yourself; never hand it to Kelvin).** Owner standing instruction, 9 Nov 2026:
captions and unlisting are part of every run. Use **Claude in Chrome** (`mcp__claude-in-chrome__*`, Kelvin's Chrome is signed in to the
Micrographics Data channel `UCyHSOix7_kCIH4gk0Esm50Q`). Do not use the built-in browser pane: it is signed in to a different Google account.
Wait until this run's Metricool posts show PUBLISHED (re-check `getScheduledPosts` every few minutes, up to ~20 minutes) so you have their
`publicUrl`; anything still pending is handled by step A + G of the next run. Covers every video with a link and `captions` not `done`.
1. **Captions.** Copy the video's srt (`-narrated.en.srt` for redos, `.en.srt` for new) into `C:\Users\User\OpenMontage\projects\_captions\`
   (Chrome uploads only accept files under the OpenMontage folder). Open `https://studio.youtube.com/video/<id>/translations`.
   - If it asks for a video language: untick "Make this the default for my channel", pick **English (United Kingdom)**, Confirm, reload.
   - Click **Edit subtitles** (not "Upload manual": its hidden input leaves YouTube's auto-transcript as the draft). In the editor, ⋮ menu →
     **Upload file** → "With timing" dialog stays open → `file_upload` the srt to the dialog's file-input ref.
   - Check the first cue matches the srt's first line (not YouTube's auto text such as "[music]" or misspelt "microraphixdata"). Then **Publish**.
   - `state <article> captions=done`.
2. **Unlist (redos only).** Only after the narrated replacement shows **Public** in Studio content. Open
   `https://studio.youtube.com/video/<old slideshow id>/edit` → Visibility → **Unlisted** → Done → **Save** ("Changes saved").
   Fill the UNLIST.md row's Done column with `Unlisted <date>`; `state <article> unlisted=done`.
3. If Chrome is not connected or Studio is signed out, skip G, say so in the final message, and leave it for the next run (never ask Kelvin to do it).

**F. Final message to Kelvin (under 150 words):** videos published (title, visibility, time, kind new/redo), links recorded from earlier runs,
captions published and old slideshows unlisted by step G, failures, counts left (pending / redo). Do not ask Kelvin to upload captions or unlist.

If Shopify or Metricool is unavailable, or a render keeps failing after two fixes, say so plainly and stop rather than guessing.
Never fall back to the old silent slideshow script (`tools/make_video.py` is retired).

## One-off videos: getting a public link for a local file (Shopify Files → Metricool)

Use this when a finished video (or thumbnail) exists only as a file on this PC and Metricool needs a public URL, for example
videos made in the weekly-content project chat. That cloud chat cannot upload files (its network blocks it), so it hands the
job to Claude Code on this PC with a task note; do the whole thing here. First proven 7 Dec 2026 (Post-Quantum Archives videos).

1. **Find and check the files** (usually `~/Downloads`, or the OneDrive `Download - onedrive` folder). Check size, resolution and
   length with `ffprobe`. If the note lists sizes and they differ, ask Kelvin before uploading (a re-download can add a few KB).
2. **Stage the uploads**: Shopify `graphql_mutation` `stagedUploadsCreate`, one input per file:
   video `{filename, mimeType:"video/mp4", resource:VIDEO, fileSize:"<exact bytes>", httpMethod:POST}`,
   image `{filename, mimeType:"image/png", resource:IMAGE, httpMethod:POST}`. Use lowercase hyphenated filenames.
3. **Send the bytes** from Git Bash with curl: every returned parameter as `--form-string "name=value"` in the order given, then
   `-F "file=@<path>"` last. Expect 204 (videos) / 201 (images). The signed policy expires in ~1 hour.
4. **Register them**: `fileCreate` with each `resourceUrl` as `originalSource`, `contentType` VIDEO or IMAGE, and an alt text.
5. **Get the links**: `graphql_query`
   `nodes(ids:[...]) { ... on Video { fileStatus originalSource { url width height fileSize } } ... on MediaImage { fileStatus image { url } } }`.
   For videos use `originalSource.url` (`cdn.shopify.com/videos/c/o/v/<key>.mp4`): the untouched file, at full resolution. If it is still
   null while PROCESSING, the same address (key from the staged upload) already serves the file. Do not use `sources`: those are
   downscaled (a 1080×1920 upload became 606×1080).
6. **Prove it is public**: `curl -sI <url>` must return `HTTP 200` with no sign-in.
7. **Schedule in Metricool** (blogId 6847926, Asia/Singapore): `getBestTimeToPostByNetwork` per network over the next 7 days,
   pick the top slot at least 2 hours ahead, then `createScheduledPost` with `media:[<mp4 url>]`, `autoPublish:true`, `draft:false`,
   and the note's exact text. YouTube: `videoThumbnailUrl` = PNG URL (if `VIDEO_THUMBNAIL_NOT_APPLICABLE`, drop it and set the
   thumbnail in Studio yourself via Chrome). TikTok: if the provider is rejected, TikTok is not connected; do not substitute a network.
8. **Verify** with `getScheduledPosts` (network, time, media, text, `plannerUrl`), then log one line per post in the weekly-content
   change log `C:\Users\User\OneDrive - Micrographics Data Pte Ltd\Download - onedrive\pipeline-change-log-2026-11.md`.
Only the uploaded files are a store change: never touch products, pages, posts, themes or redirects for this.

## TikTok safe zone (check before every TikTok upload)

Kelvin flagged this on 2 Dec and again on 7 Dec 2026: TikTok's own overlay hid the burnt-in captions and the end-card branding.
On a 1080×1920 video, TikTok covers the bottom from about **y 1450** (long description) or y 1590 (short), and the like/comment/share
column covers **x > 920** from y 850 to 1700. Captions, CTA, URL and branding must sit above y 1450 and left of x 900.
For an OpenMontage vertical render, put the caption block's top at about y 1050 (margins 90 left, 190 right).

**Vertical cut helper (added 15 Dec 2026).** After `render`, write `projects\<article>\vertical.json`
(`{"kicker", "title", "points": [{"sections": ["s2"], "head", "sub"}, ...]}`, 3-4 points covering the middle sections in order,
optional `"keep"` list to trim to 60-90 s, optional `"cta_sub"` to shorten the end-card line: keep it to two lines, about 55 characters, or its
third line hides behind the URL button) and run `& $py C:\Users\User\mgd-youtube\openmontage\om_vertical.py <article>`.
It reuses the narration, renders 1080x1920, writes `videos\<article>\vertical.mp4` under 9.5 MB and prints a check image
(`projects\<article>\review\vertical-check.png`) with both TikTok zones in red: look at it. Run one render at a time: with several
renders in parallel the HyperFrames availability check times out and Chrome stops responding.

1. **Check.** Grab 3 frames (one caption scene, one mid, the end card) and draw both zones:
   `ffmpeg -i in.mp4 -vf "select='eq(n\,180)+eq(n\,600)+eq(n\,N_END)',drawbox=y=1450:w=iw:h=ih-1450:color=red@0.35:t=fill,drawbox=x=920:y=850:w=160:h=850:color=red@0.35:t=fill,scale=360:-1,tile=3x1" -frames:v 1 check.png`
   and look at it. Nothing branded or captioned may be inside the red.
2. **Fix without the source project** (plain dark background only). Shrink to 82% and shift up-left; the border takes its colour from the
   frame's own corner, so it fades with the video:
   `ffmpeg -i in.mp4 -filter_complex "[0:v]split=2[a][b];[a]crop=8:8:8:1820,scale=1080:1920:flags=neighbor[bg];[b]scale=886:-2:flags=lanczos[fg];[bg][fg]overlay=60:40,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -crf 18 -preset slow -c:a copy -movflags +faststart out.mp4`
   This moved the Post-Quantum captions from y 1395–1560 to y 1183–1319. Re-check with step 1. If the source project is available, re-render instead.

## Studio upload when Metricool is at its limit (click path proven 18 Dec 2026)

1. Compressed copy under 9.5 MB: `ffmpeg -i <narrated.mp4> -c:v libx264 -crf 25 -preset medium -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart projects\_uploads\<article>-narrated.mp4`.
2. Open `https://studio.youtube.com/channel/UCyHSOix7_kCIH4gk0Esm50Q/videos/upload?d=ud` (opens the Upload dialog), `find` "file-input", `file_upload` the copy.
3. Fill fields with `javascript_tool`, not key-by-key typing (a typed description stalls the page): focus the box, then
   `document.execCommand('selectAll')` and `document.execCommand('insertText', false, text)` for `#title-textarea #textbox` and
   `#description-textarea #textbox`; click `tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]`, `#toggle-button` (Show more), then
   `[name="VIDEO_HAS_ALTERED_CONTENT_YES"]`; insert the comma-separated tags into `#tags-container #text-input` and press Return.
   Category is already Education and language English (United Kingdom). The video id is the youtu.be link in the dialog.
4. Next three times, click `tp-yt-paper-radio-button[name="PUBLIC"]`, check "Checks complete. No issues found.", then Publish.
5. Chapters in the description must each last at least 10 seconds or YouTube ignores them all: use the list `package` prints
   (`chapters-narrated.txt`, which already merges short ones) plus the final "Request a quote" line.
6. The PC cannot render and drive Chrome at full speed together. While a render runs, lower its priority
   (`Get-Process chrome-headless-shell,ffmpeg | % { $_.PriorityClass = 'BelowNormal' }`) before using Chrome, and never start an ffmpeg
   compress just as a render or vertical cut starts: the HyperFrames check then times out ("doctor timed out after 20s") and that step is skipped.
