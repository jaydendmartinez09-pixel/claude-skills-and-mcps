"""Timed contact sheet of a time range: py -3.12 sheet.py VIDEO START END STEP OUT.jpg [cols] [thumb_w]"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FF = r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
video, t0, t1, step, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 6
tw = int(sys.argv[7]) if len(sys.argv) > 7 else 240
tmp = Path(tempfile.mkdtemp())
times, t = [], t0
while t <= t1 + 1e-6:
    times.append(round(t, 3)); t += step
ims = []
for i, t in enumerate(times):
    p = tmp / f"{i:03d}.jpg"
    subprocess.run([FF, "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={tw}:-2", str(p)])
    if p.exists():
        ims.append((t, Image.open(p).convert("RGB")))
w, h = ims[0][1].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h), "black")
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("arialbd.ttf", max(14, tw // 12))
except Exception:
    f = ImageFont.load_default()
for k, (t, im) in enumerate(ims):
    x, y = (k % cols) * w, (k // cols) * h
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + tw // 3, y + tw // 9], fill="black")
    d.text((x + 3, y + 1), f"{t:.2f}s", fill=(255, 230, 0), font=f)
sheet.save(out, quality=85)
print(out, len(ims))
