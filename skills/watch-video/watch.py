"""Lean video "watching": one compact digest + a few timestamped contact sheets.

Usage:
  py -3.12 watch.py <youtube-url | local video> [--out DIR] [--max-frames 48] [--whisper small.en|base.en|small]
                    [--start S] [--end S] [--keep-video]

What it produces in DIR (default: ~/Videos/watch/<id or name>/):
  digest.md      metadata, chapters, YouTube "most replayed" peaks, timed transcript,
                 scene list, loudness peaks, list of contact sheets  <- read this first
  sheet_NN.jpg   4x4 grids of frames, each stamped with its exact time  <- view these
  data.json      everything machine-readable (word timings, loudness, cuts, heatmap)
  video.mp4      only with --keep-video (or when the input is a local file, it is used in place)

Speed tricks: uses YouTube captions when they exist (no Whisper), downloads <=480p,
one frame per scene (not per second), exact -ss seeks, loudness from 16 kHz mono.
"""
import argparse, json, math, re, shutil, subprocess, sys, wave
from pathlib import Path

FFDIR = Path(r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin")
FFMPEG = str(FFDIR / "ffmpeg.exe") if (FFDIR / "ffmpeg.exe").exists() else (shutil.which("ffmpeg") or "ffmpeg")
FFPROBE = str(FFDIR / "ffprobe.exe") if (FFDIR / "ffprobe.exe").exists() else (shutil.which("ffprobe") or "ffprobe")
YTDLP_DEFAULT = Path(r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\yt-dlp.yt-dlp_Microsoft.Winget.Source_8wekyb3d8bbwe\yt-dlp.exe")
YTDLP = str(YTDLP_DEFAULT) if YTDLP_DEFAULT.exists() else (shutil.which("yt-dlp") or "yt-dlp")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def ts(t):
    t = max(0.0, float(t)); m, s = divmod(t, 60); h, m = divmod(int(m), 60)
    return f"{h}:{m:02d}:{s:05.2f}" if h else f"{m:02d}:{s:05.2f}"


# ---------------------------------------------------------------- fetch
def fetch_youtube(url, out, keep):
    meta_r = run([YTDLP, "-J", "--no-warnings", "--no-playlist", url])
    if meta_r.returncode != 0:
        sys.exit("yt-dlp metadata failed:\n" + meta_r.stderr[-1500:])
    meta = json.loads(meta_r.stdout)
    # captions: prefer manual English, then auto English
    subs = run([YTDLP, "--skip-download", "--no-playlist", "--no-warnings", "--write-subs", "--write-auto-subs",
                "--sub-langs", "en.*,en", "--sub-format", "json3", "-o", str(out / "subs.%(ext)s"), url])
    vid = out / "video.mp4"
    dl = run([YTDLP, "--no-playlist", "--no-warnings", "-f", "bv*[height<=480][ext=mp4]+ba[ext=m4a]/b[height<=480]/b",
              "--merge-output-format", "mp4", "-o", str(vid), url])
    if dl.returncode != 0 or not vid.exists():
        sys.exit("yt-dlp download failed:\n" + dl.stderr[-1500:])
    return meta, vid


def caption_words(out):
    """Parse yt-dlp json3 captions into [{t0,t1,w}] (phrase-level timing is fine)."""
    files = sorted(out.glob("subs*.json3"), key=lambda p: (".en." not in p.name, "orig" in p.name))
    for f in files:
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        words = []
        for ev in j.get("events", []):
            if "segs" not in ev:
                continue
            t0 = ev.get("tStartMs", 0) / 1000; dur = ev.get("dDurationMs", 0) / 1000
            for s in ev["segs"]:
                txt = s.get("utf8", "").replace("\n", " ").strip()
                if not txt:
                    continue
                st = t0 + s.get("tOffsetMs", 0) / 1000
                words.append({"t0": round(st, 2), "t1": round(t0 + dur, 2), "w": txt})
        if words:
            return words, f.name
    return None, None


def whisper_words(wav_arr, model_name):
    from faster_whisper import WhisperModel
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, info = model.transcribe(wav_arr, word_timestamps=True, vad_filter=True, beam_size=1)
    words = []
    for s in segs:
        for w in (s.words or []):
            words.append({"t0": round(w.start, 2), "t1": round(w.end, 2), "w": w.word.strip()})
    return words


# ---------------------------------------------------------------- analysis
def probe(video):
    r = run([FFPROBE, "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", str(video)])
    j = json.loads(r.stdout or "{}")
    dur = float(j.get("format", {}).get("duration", 0) or 0)
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    return dur, v.get("width"), v.get("height"), has_audio


def load_audio(video, cut, out):
    import numpy as np
    wav = out / "audio16k.wav"
    run([FFMPEG, "-y", "-v", "error", *cut, "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    if not wav.exists() or wav.stat().st_size < 100:
        return None
    with wave.open(str(wav)) as f:
        a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    wav.unlink(missing_ok=True)
    return a


def loudness(a, off):
    import numpy as np
    hop = 16000  # 1 s
    out = []
    for i in range(0, len(a), hop):
        c = a[i:i + hop]
        out.append(round(float(20 * np.log10(np.sqrt(np.mean(c * c)) + 1e-9)), 1))
    return out


def scene_cuts(video, cut, off, thresh):
    r = run([FFMPEG, "-v", "info", *cut, "-i", str(video), "-vf", f"scale=320:-2,scdet=threshold={thresh}",
             "-an", "-f", "null", "-"])
    return [round(float(m) + off, 2) for m in re.findall(r"lavfi\.scd\.time:\s*([0-9.]+)", r.stderr)]


def pick_frames(t_start, t_end, cuts, max_frames):
    """One frame per scene (mid-scene), long scenes get extra frames, then thin/fill to max_frames."""
    bounds = [t_start] + [c for c in cuts if t_start < c < t_end] + [t_end]
    times = []
    span = max(1e-6, t_end - t_start)
    long_scene = span / max(8, max_frames // 2)
    for a, b in zip(bounds, bounds[1:]):
        L = b - a
        if L < 0.25:
            continue
        n = max(1, min(4, int(L // long_scene) + 1))
        for k in range(n):
            times.append(a + L * (k + 0.5) / n)
    if len(times) > max_frames:  # thin evenly, keep first/last
        step = (len(times) - 1) / (max_frames - 1)
        times = [times[round(i * step)] for i in range(max_frames)]
    elif len(times) < min(max_frames, 16):  # very few cuts: fill evenly
        need = min(max_frames, 16)
        times = sorted(set(times) | {t_start + span * (i + 0.5) / need for i in range(need)})
        if len(times) > max_frames:
            step = (len(times) - 1) / (max_frames - 1)
            times = [times[round(i * step)] for i in range(max_frames)]
    return [round(t, 2) for t in sorted(times)]


def grab(video, t, path, w=360):
    run([FFMPEG, "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
         "-vf", f"scale={w}:-2", "-q:v", "4", str(path)])
    return path.exists()


def contact_sheets(video, times, out, cols=4, rows=4, thumb_w=360):
    from PIL import Image, ImageDraw, ImageFont
    tmp = out / "_frames"; tmp.mkdir(exist_ok=True)
    frames = []
    for i, t in enumerate(times):
        p = tmp / f"f{i:03d}.jpg"
        if grab(video, t, p, thumb_w):
            frames.append((t, p))
    try:
        font = ImageFont.truetype("arialbd.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    sheets, per = [], cols * rows
    for s in range(0, len(frames), per):
        chunk = frames[s:s + per]
        ims = [Image.open(p).convert("RGB") for _, p in chunk]
        tw, th = ims[0].size
        sheet = Image.new("RGB", (cols * tw, math.ceil(len(ims) / cols) * th), (0, 0, 0))
        d = ImageDraw.Draw(sheet)
        for k, ((t, _), im) in enumerate(zip(chunk, ims)):
            x, y = (k % cols) * tw, (k // cols) * th
            sheet.paste(im, (x, y))
            label = ts(t)
            d.rectangle([x, y, x + 12 * len(label) + 8, y + 28], fill=(0, 0, 0))
            d.text((x + 4, y + 2), label, fill=(255, 230, 0), font=font)
        sp = out / f"sheet_{len(sheets) + 1:02d}.jpg"
        sheet.save(sp, quality=82)
        sheets.append((sp, chunk[0][0], chunk[-1][0]))
    shutil.rmtree(tmp, ignore_errors=True)
    return sheets


def transcript_lines(words, max_words=14, gap=1.2):
    lines, cur, t0, last = [], [], None, None
    for w in words:
        if t0 is None:
            t0 = w["t0"]
        if cur and (w["t0"] - (last or w["t0"]) > gap):
            lines.append((t0, " ".join(cur))); cur, t0 = [], w["t0"]
        cur.append(w["w"]); last = w["t1"]
        if w["w"][-1:] in ".?!" or len(cur) >= max_words:
            lines.append((t0, " ".join(cur))); cur, t0 = [], None
    if cur:
        lines.append((t0, " ".join(cur)))
    out = []
    for t, s in lines:  # drop rolling-caption duplicates
        s = re.sub(r"\s+", " ", s).strip()
        if s and (not out or s != out[-1][1]):
            out.append((t, s))
    return out


def heatmap_peaks(meta, n=6):
    hm = meta.get("heatmap") or []
    if not hm:
        return []
    top = sorted(hm, key=lambda h: h.get("value", 0), reverse=True)[:n]
    return sorted([(h["start_time"], h["end_time"], round(h["value"], 2)) for h in top])


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out")
    ap.add_argument("--max-frames", type=int, default=48)
    ap.add_argument("--whisper", default="small.en")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    ap.add_argument("--scene-threshold", type=float, default=12)
    ap.add_argument("--keep-video", action="store_true")
    ap.add_argument("--force-whisper", action="store_true")
    a = ap.parse_args()

    is_url = bool(re.match(r"https?://", a.src))
    meta = {}
    if is_url:
        m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{6,})", a.src)
        name = m.group(1) if m else re.sub(r"\W+", "_", a.src)[-40:]
    else:
        name = Path(a.src).stem
    out = Path(a.out) if a.out else Path.home() / "Videos" / "watch" / name
    out.mkdir(parents=True, exist_ok=True)

    if is_url:
        meta, video = fetch_youtube(a.src, out, a.keep_video)
    else:
        video = Path(a.src)
        if not video.exists():
            sys.exit(f"not found: {video}")

    dur, w, h, has_audio = probe(video)
    t_start = a.start or 0.0
    t_end = min(a.end, dur) if a.end else dur
    cut = (["-ss", str(t_start)] if a.start else []) + (["-to", str(t_end)] if a.end else [])

    # transcript
    words, source = (None, None)
    if is_url and not a.force_whisper:
        words, source = caption_words(out)
        if words and (a.start or a.end):
            words = [x for x in words if t_start <= x["t0"] <= t_end]
    audio = load_audio(video, cut, out) if has_audio else None
    if not words and audio is not None and len(audio) > 16000:
        words = whisper_words(audio, a.whisper)
        for x in words:
            x["t0"] = round(x["t0"] + t_start, 2); x["t1"] = round(x["t1"] + t_start, 2)
        source = f"whisper {a.whisper}"
    words = words or []

    loud = loudness(audio, t_start) if audio is not None else []
    cuts = scene_cuts(video, cut, t_start, a.scene_threshold)
    times = pick_frames(t_start, t_end, cuts, a.max_frames)
    sheets = contact_sheets(video, times, out)

    # loud peaks: top seconds well above the median
    peaks = []
    if loud:
        med = sorted(loud)[len(loud) // 2]
        cand = sorted(range(len(loud)), key=lambda i: loud[i], reverse=True)
        for i in cand:
            if loud[i] < med + 6 or len(peaks) >= 8:
                break
            if all(abs(i - p) > 3 for p in peaks):
                peaks.append(i)
        peaks = sorted(peaks)

    # digest
    L = [f"# {meta.get('title') or name}", ""]
    if meta:
        L.append(f"- Channel: {meta.get('channel') or meta.get('uploader')} | views {meta.get('view_count')} | likes {meta.get('like_count')} | uploaded {meta.get('upload_date')}")
    L.append(f"- Duration {ts(dur)} | {w}x{h} | analysed {ts(t_start)}-{ts(t_end)} | transcript: {source or 'none (no speech/audio)'}")
    L.append(f"- {len(cuts)} scene cuts (avg shot {((t_end - t_start) / max(1, len(cuts) + 1)):.1f}s) | {len(times)} frames on {len(sheets)} sheet(s)")
    if meta.get("description"):
        L += ["", "## Description (first 600 chars)", meta["description"][:600].strip()]
    if meta.get("chapters"):
        L += ["", "## Chapters"] + [f"- {ts(c['start_time'])} {c.get('title', '')}" for c in meta["chapters"]]
    hp = heatmap_peaks(meta)
    if hp:
        L += ["", "## Most replayed (YouTube heatmap, value 0-1)"] + [f"- {ts(s)}-{ts(e)}  {v}" for s, e, v in hp]
    if peaks:
        L += ["", "## Loudest moments (1 s bins, dBFS)", ", ".join(f"{ts(t_start + i)} ({loud[i]})" for i in peaks)]
    L += ["", "## Contact sheets (view these images)"] + [f"- {p.name}: {ts(a0)} - {ts(a1)}" for p, a0, a1 in sheets]
    L += ["", "## Scene cuts", ", ".join(ts(c) for c in cuts) if cuts else "(none detected)"]
    L += ["", "## Transcript"]
    L += [f"[{ts(t)}] {s}" for t, s in transcript_lines(words)] or ["(no speech)"]
    (out / "digest.md").write_text("\n".join(L), encoding="utf-8")
    (out / "data.json").write_text(json.dumps({
        "src": a.src, "duration": dur, "size": [w, h], "transcript_source": source, "words": words,
        "loud_1s_dBFS": loud, "cuts": cuts, "frame_times": times, "heatmap": meta.get("heatmap"),
        "chapters": meta.get("chapters"), "title": meta.get("title"), "views": meta.get("view_count")}, indent=1),
        encoding="utf-8")

    for f in out.glob("subs*.json3"):
        f.unlink(missing_ok=True)
    if is_url and not a.keep_video:
        Path(video).unlink(missing_ok=True)

    print(f"OUT {out}")
    print(f"DIGEST {out / 'digest.md'}")
    for p, a0, a1 in sheets:
        print(f"SHEET {p}  {ts(a0)}-{ts(a1)}")


if __name__ == "__main__":
    main()
