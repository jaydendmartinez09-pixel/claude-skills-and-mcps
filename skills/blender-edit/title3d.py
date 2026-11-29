"""Headless 3D title render (transparent PNG sequence or MP4) for Shorts/YouTube edits.

blender -b -P title3d.py -- --text "HE GOT CAR" --out OUTDIR [--frames 36] [--w 1080 --h 1920]
        [--engine eevee|cycles] [--samples 32] [--font path.ttf] [--color 1,0.2,0.2] [--anim slam|pop|rise]
        [--size 1.0] [--mp4] [--bg 0.05,0.05,0.07]

- eevee (default) renders in a second or so per frame; cycles uses the AMD GPU via HIP.
- Without --mp4: RGBA PNGs f_0001.png... (overlay them with ffmpeg/Blender VSE). Impact frame printed as IMPACT=n.
"""
import argparse, math, sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--text", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--frames", type=int, default=36)
ap.add_argument("--w", type=int, default=1080)
ap.add_argument("--h", type=int, default=1920)
ap.add_argument("--engine", default="eevee")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--font", default=r"C:\Windows\Fonts\ariblk.ttf")
ap.add_argument("--color", default="1,0.18,0.12")
ap.add_argument("--anim", default="slam")
ap.add_argument("--size", type=float, default=1.0)
ap.add_argument("--mp4", action="store_true")
ap.add_argument("--bg")
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, a.frames
scn.render.fps = 30
scn.render.resolution_x, scn.render.resolution_y = a.w, a.h
scn.render.resolution_percentage = 100

# ---- engine
if a.engine == "cycles":
    scn.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scn.cycles.device = "GPU"
    except Exception as e:
        print("GPU setup failed, using CPU:", e)
    scn.cycles.samples = a.samples
    scn.cycles.use_denoising = True
else:
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    try:
        scn.eevee.taa_render_samples = a.samples
        scn.eevee.use_raytracing = True
    except Exception:
        pass
try:
    scn.view_settings.view_transform = "Standard"  # graphics: keep brand colours saturated (AgX washes them out)
    scn.view_settings.look = "None"
except Exception:
    pass
scn.render.use_motion_blur = True

# ---- world
world = bpy.data.worlds.new("W"); scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.02, 0.02, 0.03, 1); bg.inputs[1].default_value = 0.6
scn.render.film_transparent = not a.bg

# ---- text
bpy.ops.object.text_add(location=(0, 0, 0))
txt = bpy.context.object
txt.data.body = a.text
txt.data.align_x, txt.data.align_y = "CENTER", "CENTER"
if a.font:
    txt.data.font = bpy.data.fonts.load(a.font)
txt.data.extrude = 0.12; txt.data.bevel_depth = 0.025; txt.data.bevel_resolution = 4
txt.data.size = a.size
txt.rotation_euler = (math.radians(90), 0, 0)

col = [float(c) for c in a.color.split(",")] + [1]
mat = bpy.data.materials.new("Title"); mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = col
bsdf.inputs["Roughness"].default_value = 0.18
bsdf.inputs["Metallic"].default_value = 0.0
if "Emission Color" in bsdf.inputs:  # slight self-glow so the face colour stays saturated under AgX
    bsdf.inputs["Emission Color"].default_value = col
    bsdf.inputs["Emission Strength"].default_value = 0.35
for name in ("Coat Weight", "Clearcoat"):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = 1.0
txt.data.materials.append(mat)

# fit text width to ~80% of frame
bpy.context.view_layer.update()
dims = txt.dimensions
cam_data = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_data)
scn.collection.objects.link(cam); scn.camera = cam
cam_data.lens = 50
aspect = a.w / a.h
cam_data.sensor_fit = "AUTO"
fill = 0.8 if aspect < 1 else 0.65  # share of frame width the settled text spans
dist = max(dims.x / (fill * min(1, aspect)) * 1.3, 2.5)
cam.location = (0, -dist, 0); cam.rotation_euler = (math.radians(90), 0, 0)

# ---- lights: key, rim, fill
def light(kind, loc, energy, color=(1, 1, 1), size=3):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = color
    if hasattr(d, "size"): d.size = size
    o = bpy.data.objects.new(kind, d); o.location = loc; scn.collection.objects.link(o)
    o.rotation_euler = (0, 0, 0)
    c = o.constraints.new("TRACK_TO"); c.target = txt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
light("AREA", (-3, -4, 3), 900, (1, 0.95, 0.9), 4)
light("AREA", (4, 2, 2), 1400, (0.5, 0.7, 1.0), 2)
light("AREA", (0, -5, -2), 250, (1, 0.6, 0.4), 6)

# ---- animation
F = a.frames
impact = max(2, round(0.42 * F))
def key(fr, loc=None, rot=None, scale=None):
    scn.frame_set(fr)
    if loc is not None: txt.location = loc; txt.keyframe_insert("location", frame=fr)
    if rot is not None: txt.rotation_euler = rot; txt.keyframe_insert("rotation_euler", frame=fr)
    if scale is not None: txt.scale = (scale,) * 3; txt.keyframe_insert("scale", frame=fr)
R = math.radians
if a.anim == "slam":
    key(1, (0, dist * 1.6, 0), (R(90), R(-25), R(-35)), 1.0)
    key(impact, (0, -0.15, 0), (R(90), R(4), R(2)), 1.06)
    key(impact + 3, (0, 0.05, 0), (R(90), R(-1.5), 0), 0.98)
    key(impact + 7, (0, 0, 0), (R(90), 0, 0), 1.0)
    key(F, (0, 0.25, 0), (R(90), 0, R(4)), 1.0)
elif a.anim == "pop":
    key(1, (0, 0, 0), (R(90), 0, 0), 0.01)
    key(impact, (0, 0, 0), (R(90), 0, 0), 1.15)
    key(impact + 4, (0, 0, 0), (R(90), 0, 0), 0.96)
    key(impact + 8, (0, 0, 0), (R(90), 0, 0), 1.0)
    key(F, (0, 0, 0), (R(90), 0, R(5)), 1.03)
else:  # rise
    key(1, (0, 0, -dims.y * 2.5), (R(60), 0, 0), 1.0)
    key(impact, (0, 0, 0), (R(90), 0, 0), 1.0)
    key(F, (0, 0.2, 0.1), (R(92), 0, R(3)), 1.0)
for fc in (txt.animation_data.action.fcurves if hasattr(txt.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"; kp.easing = "EASE_OUT"

# ---- output
import os
os.makedirs(a.out, exist_ok=True)
if a.mp4:
    if a.bg:
        bg.inputs[0].default_value = [float(c) for c in a.bg.split(",")] + [1]
    scn.render.film_transparent = False
    scn.render.image_settings.file_format = "FFMPEG"
    scn.render.ffmpeg.format = "MPEG4"; scn.render.ffmpeg.codec = "H264"
    scn.render.ffmpeg.constant_rate_factor = "HIGH"
    scn.render.filepath = os.path.join(a.out, "title.mp4")
else:
    scn.render.image_settings.file_format = "PNG"; scn.render.image_settings.color_mode = "RGBA"
    scn.render.filepath = os.path.join(a.out, "f_")
print(f"IMPACT={impact}")
bpy.ops.render.render(animation=True)
print("RENDERED", a.out)
