---
name: watch-video
description: Use whenever you need to watch, understand, review or summarize a video (YouTube URL, Short, or local file such as OBS/Medal recordings) - gets ~99% of it from one text digest plus a few timestamped contact sheets instead of frame-by-frame viewing.
---

# Watch a video cheaply

Run (Python 3.12 has faster-whisper, numpy, Pillow; yt-dlp and ffmpeg are installed via winget):

```
py -3.12 "C:\Users\Jayden . M\.claude\skills\watch-video\watch.py" "<url or file>"
```

Options: `--start S --end S` (only a section), `--max-frames 48` (raise to 96 for long or fast-cut videos, lower to 16 for a quick look), `--keep-video` (keep the 480p download for editing), `--force-whisper` (ignore YouTube captions), `--whisper base.en` (faster) / `small` (non-English).

It prints `OUT`, `DIGEST` and `SHEET` paths. Output goes to `~/Videos/watch/<video id or file name>/`.

## How to read the output (in this order, stop as soon as you know enough)

1. Read `digest.md`: title, stats, chapters, YouTube "most replayed" peaks, loudest seconds, scene-cut list, timed transcript.
2. View the `sheet_NN.jpg` images with Read. Each tile is stamped with its exact time; one tile per shot, extra tiles for long shots.
3. Only if a moment is still unclear: grab exact frames with
   `ffmpeg -ss <t> -i video.mp4 -frames:v 1 -vf scale=720:-2 frame.jpg` (needs `--keep-video`), or rerun with `--start/--end` and more frames for that section.

Don't extract frames per second or view more than ~4 sheets unless asked. You can't hear audio: say so when judging music or sound effects, and rely on the transcript and loudness peaks.
