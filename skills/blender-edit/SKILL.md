---
name: blender-edit
description: Use when making or upgrading Jay's videos/Shorts with high-end edits - 3D titles and motion graphics rendered headless in Blender 5.3 on his RX 6700 XT, plus the local editing toolchain (ffmpeg, MoviePy, PySceneDetect, auto-editor) and the editing playbook learned from top editors.
---

# Blender + local editing toolkit (Jay's PC)

Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (always `-b --factory-startup`).
GPU: AMD RX 6700 XT. EEVEE renders 1080x1920 at ~0.35 s/frame; Cycles uses HIP (`--engine cycles`).
ffmpeg: `C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe` (not on PATH).
Python 3.12 (`py -3.12`): moviepy 2.1, scenedetect 0.7 (opencv), auto-editor (`py -3.12 -m auto_editor clip.mp4 --margin 0.2s` cuts silences), faster-whisper, Pillow, numpy.
If a Python download fails with CERTIFICATE_VERIFY_FAILED, set `SSL_CERT_FILE` to `py -3.12 -c "import certifi;print(certifi.where())"` for that process.

## 3D title (transparent overlay)
`blender -b --factory-startup -P title3d.py -- --text "HE GOT CAR" --out DIR [--frames 36] [--anim slam|pop|rise] [--color 1,0.22,0.06] [--w 1080 --h 1920] [--engine cycles] [--mp4 --bg r,g,b]`
- Writes RGBA `f_0001.png...` and prints `IMPACT=n` (frame where the text lands): put the hit SFX + screen shake on that frame.
- Defaults: Arial Black, glossy clear-coat, Standard colour (AgX desaturates brand colours), text fills ~80% of a vertical frame.
- Overlay: `ffmpeg -i base.mp4 -framerate 30 -i DIR/f_%04d.png -filter_complex "[0][1]overlay=0:H*0.18:enable='between(t,T0,T1)'" ...` (offset the PNG input with `-itsoffset T0`).
- Always render once and look at frames (before impact / impact / end) before using it.

## Toon-explainer kit (see toon-explainer-style.md)
- `toonchar.py` (Pillow): `draw(Char(...), pose, face)` -> transparent PNG characters (newsboy/bowler/tophat, vest/suit, smug/worried/shock/angry/happy/wink, kneel, saw).
- `railkit.py` (bpy): `reset`, `sky`, `sun`, `strata_mat` (banded canyon rock + real quarry_wall relief, optional blue haze), `tex_mat` (Poly Haven texture + toon tint), `canyon_wall`, `track` (gaps + scattered gravel), `locomotive`, `lattice_tower`, `truss_bridge`, `crane`, `mesa`, `haze_box` (fog volume), `billboard` (camera-facing PNG/sequence; `full_face=True` for top-down), `text_plane`, `camera`, `key_cam` (key by frame; `CONSTANT` on a shot's last key = hard cut).
- `sheet.py` (timed contact sheet of a range), `compare.py` (reference vs rebuild stills), `get_polyhaven.py OUT id...` (CC0 textures/HDRIs).
- Assets on disk (`assets/`): Poly Haven 2K CC0 `cliff_side`, `quarry_wall`, `rocky_gravel`, `red_laterite_soil_stones`, `sandy_gravel`, HDRI `kloofendal_48d_partly_cloudy_puresky`; fonts Montserrat Black/ExtraBold (OFL).
- Speed: EEVEE with motion blur at 540x960 is ~1.5-2 s/frame here; preview with 10-12 `--stills` first, full render in the background.
- Gotchas: Python in Git Bash turns `/c/Users/...` into `C:\c\Users`, so pass Windows paths via PowerShell. Never write `C:\Users` inside a normal Python string in a patch (\U escape): use a raw string or a script file.

## Rules
- Our own fonts/logos only (Windows fonts: ariblk, impact, bahnschrift, seguibl). Never copy another creator's assets.
- Zooms: animate scale and position with the SAME easing curve and keyframe times, or the zoom drifts sideways (Finzar's "classic keyframe problem").
- Blender's VSE is clunky by hand but fine from scripts; use Blender for 3D/graphics passes and ffmpeg/MoviePy to assemble.
- See `playbook.md` in this folder for the editing techniques distilled from top editors.
