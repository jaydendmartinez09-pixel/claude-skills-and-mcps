"""Objective reference-vs-rebuild comparison.
py -3.12 analyze_pair.py REF.mp4 REBUILD.mp4 OUTDIR [--t1 11.7] [--step 0.5]
Writes OUTDIR/pair_report.md, OUTDIR/pair_sheet.jpg (ref top / rebuild bottom every --step s) and pair_metrics.json.
Metrics per 0.1 s: mean RGB, luma, saturation, hue histogram distance, edge density (detail), motion energy
(mean abs diff to previous sample), and SSIM-like structural similarity on 90x160 greyscale."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FF = r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"


def frames(path, t1, fps=10, w=90, h=160):
    cmd = [FF, "-v", "error", "-i", path, "-t", str(t1), "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    n = len(a) // (w * h * 3)
    return a[: n * w * h * 3].reshape(n, h, w, 3).astype(np.float32) / 255


def stats(F):
    out = []
    prev = None
    for f in F:
        r, g, b = f[..., 0], f[..., 1], f[..., 2]
        mx, mn = f.max(-1), f.min(-1)
        sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0)
        luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
        gx = np.abs(np.diff(luma, axis=1)).mean(); gy = np.abs(np.diff(luma, axis=0)).mean()
        mot = float(np.abs(f - prev).mean()) if prev is not None else 0.0
        prev = f
        out.append(dict(rgb=[float(r.mean()), float(g.mean()), float(b.mean())], luma=float(luma.mean()),
                        contrast=float(luma.std()), sat=float(sat.mean()), edges=float(gx + gy), motion=mot))
    return out


def ssim(a, b):
    a = a.mean(-1); b = b.mean(-1)
    ma, mb = a.mean(), b.mean(); va, vb = a.var(), b.var(); cov = ((a - ma) * (b - mb)).mean()
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    return float(((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def cuts(st, thr=0.12):
    return [round(i / 10, 1) for i, s in enumerate(st) if s["motion"] > thr]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref"); ap.add_argument("reb"); ap.add_argument("out")
    ap.add_argument("--t1", type=float, default=11.7); ap.add_argument("--step", type=float, default=0.5)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    R, B = frames(a.ref, a.t1), frames(a.reb, a.t1)
    n = min(len(R), len(B)); R, B = R[:n], B[:n]
    sr, sb = stats(R), stats(B)
    sim = [ssim(R[i], B[i]) for i in range(n)]
    # per-half-second table
    rows = []
    k = int(a.step * 10)
    for i in range(0, n, k):
        j = slice(i, min(n, i + k))
        def avg(S, key): return float(np.mean([s[key] for s in S[j]]))
        rows.append(dict(t=round(i / 10, 1), sim=float(np.mean(sim[j])),
                         luma=(avg(sr, "luma"), avg(sb, "luma")), sat=(avg(sr, "sat"), avg(sb, "sat")),
                         contrast=(avg(sr, "contrast"), avg(sb, "contrast")), edges=(avg(sr, "edges"), avg(sb, "edges")),
                         motion=(avg(sr, "motion"), avg(sb, "motion")),
                         rgb=([float(np.mean([s["rgb"][c] for s in sr[j]])) for c in range(3)],
                              [float(np.mean([s["rgb"][c] for s in sb[j]])) for c in range(3)])))
    tot = lambda S, key: float(np.mean([s[key] for s in S]))
    L = ["# Reference vs rebuild", "",
         f"Frames compared: {n} (10 fps, 0-{a.t1}s). Mean structural similarity: {np.mean(sim):.3f} (1.0 = identical layout/tones).", "",
         "| metric | reference | rebuild | gap |", "|---|---|---|---|"]
    for key in ("luma", "contrast", "sat", "edges", "motion"):
        x, y = tot(sr, key), tot(sb, key)
        L.append(f"| {key} | {x:.3f} | {y:.3f} | {(y - x) / max(x, 1e-6) * 100:+.0f}% |")
    L += ["", f"Cut-like jumps (motion spike) ref: {cuts(sr)}", f"Cut-like jumps rebuild: {cuts(sb)}", "",
          "| t | sim | luma ref/reb | sat ref/reb | contrast | detail(edges) | motion | mean RGB ref -> reb |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f2 = lambda p: f"{p[0]:.2f}/{p[1]:.2f}"
        L.append(f"| {r['t']} | {r['sim']:.2f} | {f2(r['luma'])} | {f2(r['sat'])} | {f2(r['contrast'])} | {f2(r['edges'])} | {f2(r['motion'])} | "
                 f"{tuple(round(c, 2) for c in r['rgb'][0])} -> {tuple(round(c, 2) for c in r['rgb'][1])} |")
    (out / "pair_report.md").write_text("\n".join(L), encoding="utf-8")
    (out / "pair_metrics.json").write_text(json.dumps(dict(rows=rows, sim=sim), indent=1))
    # sheet
    times = [i * a.step for i in range(int(a.t1 / a.step) + 1)]
    tw, th = 135, 240
    sheet = Image.new("RGB", (tw * len(times), th * 2), "black"); d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("arialbd.ttf", 14)
    for i, t in enumerate(times):
        for row, src in enumerate((a.ref, a.reb)):
            p = out / f"_s{row}_{i}.jpg"
            subprocess.run([FF, "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(p)])
            if p.exists():
                sheet.paste(Image.open(p).convert("RGB"), (i * tw, row * th)); p.unlink()
        d.rectangle([i * tw, 0, i * tw + 44, 16], fill="black"); d.text((i * tw + 2, 0), f"{t:.1f}", fill=(255, 230, 0), font=f)
    sheet.save(out / "pair_sheet.jpg", quality=86)
    print("\n".join(L[:12]))


if __name__ == "__main__":
    main()
