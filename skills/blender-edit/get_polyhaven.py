"""Download CC0 Poly Haven textures/HDRIs. py -3.12 get_polyhaven.py OUTDIR id1 id2 ... [--res 2k]
Textures -> OUTDIR/<id>/{diff,nor_gl,rough,disp}.jpg ; HDRIs -> OUTDIR/<id>.hdr"""
import json, os, sys, urllib.request, ssl
try:
    import certifi; CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = None
args = [a for a in sys.argv[1:] if not a.startswith("--")]
res = "2k"
if "--res" in sys.argv:
    res = sys.argv[sys.argv.index("--res") + 1]; args.remove(res)
out, ids = args[0], args[1:]
os.makedirs(out, exist_ok=True)
UA = {"User-Agent": "blender-edit-kit/1.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), context=CTX, timeout=60).read()


for aid in ids:
    files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
    if "hdri" in files:
        url = files["hdri"][res]["hdr"]["url"]
        open(os.path.join(out, f"{aid}.hdr"), "wb").write(get(url)); print("hdri", aid); continue
    d = os.path.join(out, aid); os.makedirs(d, exist_ok=True)
    for key, name in (("Diffuse", "diff"), ("nor_gl", "nor_gl"), ("Rough", "rough"), ("Displacement", "disp")):
        if key in files and res in files[key]:
            fmt = "jpg" if "jpg" in files[key][res] else "png"
            open(os.path.join(d, f"{name}.{fmt}"), "wb").write(get(files[key][res][fmt]["url"]))
    print("texture", aid, os.listdir(d))
