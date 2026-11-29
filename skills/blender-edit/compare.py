"""Reference vs rebuild sheet. py -3.12 compare.py REF.mp4 STILLS_DIR OUT.jpg FPS frame1,frame2,...  (frames are 1-based)
Top row: reference at (frame-1)/fps seconds. Bottom row: STILLS_DIR/still_####.png"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FF = r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
ref, sd, out, fps = sys.argv[1], Path(sys.argv[2]), sys.argv[3], float(sys.argv[4])
frames = [int(x) for x in sys.argv[5].split(",")]
tw, th = 180, 320
tmp = Path(tempfile.mkdtemp())
sheet = Image.new("RGB", (tw * len(frames), th * 2), "black")
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype("arialbd.ttf", 16)
for i, fr in enumerate(frames):
    t = (fr - 1) / fps
    p = tmp / f"{i}.jpg"
    subprocess.run([FF, "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", ref, "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(p)])
    if p.exists():
        sheet.paste(Image.open(p).convert("RGB"), (i * tw, 0))
    sp = sd / f"still_{fr:04d}.png"
    if sp.exists():
        sheet.paste(Image.open(sp).convert("RGB").resize((tw, th)), (i * tw, th))
    d.rectangle([i * tw, 0, i * tw + 62, 20], fill="black")
    d.text((i * tw + 3, 1), f"{t:.2f}s", fill=(255, 230, 0), font=f)
sheet.save(out, quality=88)
print(out)
