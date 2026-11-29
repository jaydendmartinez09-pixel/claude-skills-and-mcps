---
name: kiwie-publish
description: Use when Jay asks for a Kiwie video/Short to be made and posted (or says "make a kiwie short", "post this to kiwie", "one-prompt video"): pick the source, watch it, edit a retention-optimized Short, and upload it to the Kiwie YouTube channel with no further questions.
---

# One-prompt Kiwie Short -> YouTube

Jay's one prompt is the approval to publish. Post public immediately unless the prompt says otherwise. Don't send files to his phone.

## 1. Source (pick from the prompt)
- **Trending video**: Jay's existing chart-to-Shorts system (ShortsReedit, `C:\Users\Jayden . M\ShortsReedit\`) or a URL he gives. Prefer Creative Commons or clearly transformative edits (commentary, reaction, captions plus re-cut). A straight re-upload of someone else's clip risks Content ID claims and strikes on Kiwie: if the source isn't CC or Kiwie's own, add real transformation or flag it in the final message.
- **Own gameplay**: newest file in `C:\Users\Jayden . M\Videos` (OBS) or Medal clips. Re-check for the newest file each time.
- **Generated**: script, voiceover and motion graphics with the remotion-motion-graphics / blender-3d-titles / pro-auto-edit skills.

## 2. Watch it (lean)
`py -3.12 "C:\Users\Jayden . M\.claude\skills\watch-video\watch.py" "<url or file>" --keep-video`
Read digest.md, then the sheets. Use "Most replayed" and the loudest moments to pick the hook.

## 3. Edit
Use ShortsReedit's helpers (`build.py`/`build3.py` patterns: 1080x1920, safe areas, word-by-word captions, hook in first second, loudnorm -14 LUFS with limiter). 15-35 s, loopable ending. Check with `metrics.py` and `safezone.py`, then re-watch the output with watch.py (`--max-frames 16`).

## 4. Publish (public, via YouTube Studio in Chrome) - default until the API audit passes
Claude in Chrome: use **Browser 1** (deviceId `678870e6-cb90-408f-bcbc-0ac8ce96937d`, signed in to 2Kiwie). Browser 2 is a different Google account (KaBlooney / NatureN'Such): never upload there.
1. The extension only passes files under 10 MB. Re-encode to fit first, keeping 1080x1920:
   `ffmpeg -i out.mp4 -c:v libx264 -preset slow -b:v <kbps> -maxrate <kbps> -bufsize <2x> -c:a aac -b:a 128k -movflags +faststart out_upload.mp4` with `kbps = 9.0*8192/seconds - 140` (check size < 10,000,000 bytes).
2. `select_browser` Browser 1 -> new tab -> `https://www.youtube.com/channel_switcher` and confirm the check mark is on **2Kiwie** -> `https://studio.youtube.com/` and confirm the URL has channel `UCshc_17SzhAgoApPEO4rsvQ`.
3. Click "Upload videos", `find` the hidden file-input, `file_upload` out_upload.mp4 to it.
4. Details: title (under 60 chars, hooky), description (1-2 lines + 3 hashtags), "No, it's not made for kids". Altered/synthetic content: Yes only if it shows realistic AI-made people or events.
5. Next through Video elements and Checks (wait for the copyright check; if it flags a claim, stop and tell Jay instead of publishing). Visibility: **Public** -> Publish. Copy the video link from the final dialog, close the tab, report the link.

## 4b. Publish via API (private until the audit passes; good for files over 10 MB)
`py -3.12 "C:\Users\Jayden . M\.claude\skills\kiwie-publish\youtube_upload.py" upload <out.mp4> --title "<hooky title, under 60 chars>" --description "<1-2 lines + 3 hashtags>" --tags "..." --category 20`
Prints URL and the actual privacy. While the audit is pending it lands private: tell Jay to flip it to Public in Studio, or do it in Browser 1 (Content -> video -> Visibility -> Public). Audit answers: https://claude.ai/artifact/B2fhozHuuUc2rpoaAa9YK7

## One-time setup (Jay does the Google sign-ins)
1. console.cloud.google.com -> new project "Kiwie Uploader" -> enable **YouTube Data API v3**.
2. OAuth consent screen: External, add his Google account as a test user, then **Publish app** (otherwise tokens expire every 7 days).
3. Credentials -> Create OAuth client ID -> **Desktop app** -> download JSON -> save as `client_secret.json` in this folder.
4. Run `py -3.12 youtube_upload.py auth` and pick the Kiwie channel in the browser.
5. Public uploads from a new API project stay private until Google's free **YouTube API Services audit** passes (form: support.google.com/youtube/contact/yt_api_form). Until then: uploads land private, or use Metricool/YouTube Studio for the public step.

Quota: about 6 uploads/day on the default 10,000 units.
