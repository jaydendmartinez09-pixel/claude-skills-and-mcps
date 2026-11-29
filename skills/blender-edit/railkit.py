"""Toon 3D world kit for "railroad explainer" Shorts (Blender 5.3, bpy). Import inside a blender -b -P script:

    import sys; sys.path.insert(0, KIT_DIR); import railkit as rk
    rk.reset(fps=30, w=1080, h=1920)
    rk.sky(); rk.sun()
    rk.track(y0=-60, y1=400) ...

Everything is procedural (no downloaded assets). Units: metres. Track runs along +Y.
"""
import math, random
import bpy
from mathutils import Vector

R = math.radians


# ------------------------------------------------------------------ scene
def reset(fps=30, w=1080, h=1920, pct=100, engine="eevee"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = fps
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, pct
    eng = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    s.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    try:
        s.eevee.taa_render_samples = 24
        s.eevee.use_shadows = True
    except Exception:
        pass
    s.view_settings.view_transform = "Standard"
    for look in ("Medium High Contrast", "Standard - Medium High Contrast", "None"):
        try:
            s.view_settings.look = look
            break
        except Exception:
            pass
    s.view_settings.exposure = -0.15
    s.render.use_motion_blur = True
    try:
        s.render.motion_blur_shutter = 0.9
    except Exception:
        pass
    return s


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, emit_color=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*(emit_color or color), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def _assign(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)
    return obj


def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    return _assign(o, m)


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    return _assign(o, m)


def sphere(name, loc, r, m, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.shade_smooth()
    return _assign(o, m)


def plane(name, loc, size, m, rot=(0, 0, 0), cuts=0):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, 1)
    if cuts:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.subdivide(number_cuts=cuts)
        bpy.ops.object.mode_set(mode="OBJECT")
    return _assign(o, m)


# ------------------------------------------------------------------ world / light
def sky(top=(0.03, 0.18, 0.75), horizon=(0.45, 0.65, 0.95), clouds=0.95, strength=0.55):
    w = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_WORLD":
            N.remove(n)
    out = [n for n in N if n.type == "OUTPUT_WORLD"][0]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].position = 0.45; ramp.color_ramp.elements[1].color = (*top, 1)
    L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    # clouds: noise projected on a flat sky plane (dir.xy / dir.z)
    div = N.new("ShaderNodeVectorMath"); div.operation = "DIVIDE"
    L.new(tc.outputs["Generated"], div.inputs[0])
    comb = N.new("ShaderNodeCombineXYZ")
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.08
    L.new(sep.outputs["Z"], mx.inputs[0])
    for k in ("X", "Y", "Z"):
        L.new(mx.outputs[0], comb.inputs[k])
    L.new(comb.outputs[0], div.inputs[1])
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 6
    L.new(div.outputs[0], noise.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.52; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr.color_ramp.elements[1].position = 0.72; cr.color_ramp.elements[1].color = (clouds, clouds, clouds, 1)
    L.new(noise.outputs["Fac"], cr.inputs["Fac"])
    # fade clouds near horizon and below
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.02; hz.inputs["From Max"].default_value = 0.25
    L.new(sep.outputs["Z"], hz.inputs["Value"])
    mulc = N.new("ShaderNodeMath"); mulc.operation = "MULTIPLY"
    L.new(cr.outputs["Color"], mulc.inputs[0]); L.new(hz.outputs["Result"], mulc.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(mulc.outputs[0], mix.inputs["Factor"])
    L.new(ramp.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (1, 1, 1, 1)
    bg = N.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    L.new(mix.outputs["Result"], bg.inputs["Color"])
    L.new(bg.outputs[0], out.inputs["Surface"])
    return w


def sun(rot=(R(50), R(10), R(35)), energy=4.0, color=(1, 0.96, 0.9)):
    d = bpy.data.lights.new("Sun", "SUN"); d.energy = energy; d.color = color
    d.angle = R(3)
    o = bpy.data.objects.new("Sun", d); o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ procedural materials
def strata_mat(name, colors=((0.32, 0.02, 0.03), (0.62, 0.07, 0.04), (0.85, 0.22, 0.05), (0.45, 0.03, 0.06), (0.7, 0.12, 0.04)), scale=0.22, warp=6.0, haze=None, haze_top=0.0, haze_bottom=-150.0,
               noise_scale=0.15, overlay=0.45):
    """Layered canyon rock: horizontal bands (by world Z) warped by noise.
    noise_scale = size of the band warp noise (smaller = broader, calmer bands); overlay = strength of the photo rock detail."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    colors = colors or ((0.32, 0.02, 0.03), (0.62, 0.07, 0.04), (0.85, 0.22, 0.05), (0.45, 0.03, 0.06), (0.7, 0.12, 0.04))
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = noise_scale; noise.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], noise.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"
    L.new(noise.outputs["Fac"], mul.inputs[0]); mul.inputs[1].default_value = warp; L.new(sep.outputs["Z"], mul.inputs[2])
    wave = N.new("ShaderNodeMath"); wave.operation = "MULTIPLY"; wave.inputs[1].default_value = scale
    L.new(mul.outputs[0], wave.inputs[0])
    frac = N.new("ShaderNodeMath"); frac.operation = "FRACT"; L.new(wave.outputs[0], frac.inputs[0])
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    n = len(colors)
    cr.elements[0].color = (*colors[0], 1)
    for i in range(1, n):
        e = cr.elements.new(i / n); e.color = (*colors[i], 1)
    if len(cr.elements) > n:
        cr.elements.remove(cr.elements[-1])
    L.new(frac.outputs[0], ramp.inputs["Fac"])
    col_out = ramp.outputs["Color"]
    if haze:
        geo = N.new("ShaderNodeNewGeometry"); sz = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sz.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = haze_top; mr.inputs["From Max"].default_value = haze_bottom
        L.new(sz.outputs["Z"], mr.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(mr.outputs["Result"], mx.inputs["Factor"])
        L.new(col_out, mx.inputs["A"]); mx.inputs["B"].default_value = (*haze, 1)
        col_out = mx.outputs["Result"]
        L.new(col_out, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.15
    L.new(col_out, b.inputs["Base Color"])
    try:
        import os
        dcol, dnor = _ph_nodes(nt, os.path.join(PH, "quarry_wall"), 0.08)
        ov = N.new("ShaderNodeMix"); ov.data_type = "RGBA"; ov.blend_type = "OVERLAY"; ov.inputs["Factor"].default_value = overlay
        L.new(col_out, ov.inputs["A"]); L.new(dcol, ov.inputs["B"])
        L.new(ov.outputs["Result"], b.inputs["Base Color"]); L.new(dnor, b.inputs["Normal"])
        return m
    except Exception as e:
        print("strata detail skipped:", e)
    # bump for rocky relief
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 2.5; n2.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    L.new(n2.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def ground_mat(name, c1, c2, scale=3.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def brick_mat(name, color, mortar, scale=1.0, brick_width=0.5, row_height=0.25, mortar_size=0.02, vertical=True,
              color2=None, rough=0.6, metal=0.0, emit=0.0):
    """Brick/tile pattern in world space. vertical=True maps world X/Z (walls and stacked bars facing -Y),
    False maps X/Y (floor tiles)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    tc = N.new("ShaderNodeNewGeometry")  # world position, so scaled boxes keep real brick sizes
    src = tc.outputs["Position"]
    if vertical:
        sep = N.new("ShaderNodeSeparateXYZ"); com = N.new("ShaderNodeCombineXYZ")
        L.new(tc.outputs["Position"], sep.inputs[0])
        L.new(sep.outputs["X"], com.inputs["X"]); L.new(sep.outputs["Z"], com.inputs["Y"]); L.new(sep.outputs["Y"], com.inputs["Z"])
        src = com.outputs[0]
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = scale; br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Brick Width"].default_value = brick_width; br.inputs["Row Height"].default_value = row_height
    br.inputs["Color1"].default_value = (*color, 1); br.inputs["Color2"].default_value = (*(color2 or color), 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    L.new(src, br.inputs["Vector"]); L.new(br.outputs["Color"], b.inputs["Base Color"])
    if emit:
        L.new(br.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m


PH = r"C:\Users\Jayden . M\.claude\skills\blender-edit\assets\polyhaven"


def _ph_nodes(nt, tex_dir, scale, coord="Object"):
    """Returns (color_socket, normal_socket) for a Poly Haven texture folder, box projected."""
    import os
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs[coord], mp.inputs["Vector"])
    def img(name, non_color=False):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(tex_dir, name), check_existing=True)
        t.projection = "BOX"; t.projection_blend = 0.3
        if non_color:
            t.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    d = img("diff.jpg"); n = img("nor_gl.jpg", True)
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2
    L.new(n.outputs["Color"], nm.inputs["Color"])
    return d.outputs["Color"], nm.outputs["Normal"]


def tex_mat(name, tex, scale=1.0, tint=None, tint_mix=0.0, rough=0.85, blend="MULTIPLY"):
    """Real-texture material (Poly Haven id under assets/polyhaven), optionally pushed toward a toon tint.
    blend="MULTIPLY" darkens toward the tint; "MIX" keeps the tint's brightness (better for bright toon ground)."""
    import os
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    col, nor = _ph_nodes(nt, os.path.join(PH, tex), scale)
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
        mx.inputs["Factor"].default_value = tint_mix; L.new(col, mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1)
        col = mx.outputs["Result"]
    L.new(col, b.inputs["Base Color"]); L.new(nor, b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ pieces
def canyon_wall(name, x, y0, y1, height, depth=-2, side=1, colors=None, jag=1.2, seed=1, haze=None, strata_scale=0.22,
                haze_top=0.0, haze_bottom=-150.0, warp=6.0, noise_scale=0.15, overlay=0.45, flute=False, mat_override=None):
    """Vertical rock wall facing the track (side=+1 wall is at +x facing -x).
    flute=True stretches the displacement noise vertically so folds run up the wall (red canyon look)."""
    custom = colors or haze or warp != 6.0 or noise_scale != 0.15 or overlay != 0.45 or strata_scale != 0.22
    if mat_override is not None:
        m = mat_override
    elif custom:
        m = strata_mat(name + "_m", colors, scale=strata_scale, warp=warp, haze=haze, haze_top=haze_top, haze_bottom=haze_bottom,
                       noise_scale=noise_scale, overlay=overlay)
    else:
        m = strata_mat("strata_red")
    L = y1 - y0
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=max(8, int(L / 3)), y_subdivisions=max(6, int((height - depth) / 3)),
                                    size=1, location=(x, (y0 + y1) / 2, (height + depth) / 2), rotation=(0, R(90), 0))
    o = bpy.context.object; o.name = name
    o.scale = ((height - depth), L, 1)
    bpy.ops.object.transform_apply(scale=True)
    rnd = random.Random(seed)
    tex = bpy.data.textures.new(name + "_tex", "CLOUDS"); tex.noise_scale = 6.0
    mod = o.modifiers.new("disp", "DISPLACE"); mod.texture = tex; mod.strength = jag * 3 * -side; mod.mid_level = 0.5
    if flute:  # vertical folds: sample the noise through an empty stretched 5x along Z
        e = bpy.data.objects.new(name + "_flute", None); bpy.context.scene.collection.objects.link(e)
        e.location = (x, (y0 + y1) / 2, 0); e.scale = (1, 1, 5)
        mod.texture_coords = "OBJECT"; mod.texture_coords_object = e
        tex.noise_scale = 3.0; mod.strength = jag * 2 * -side
    o.modifiers.new("smooth", "SUBSURF").levels = 1
    _assign(o, m)
    return o


def _sock(sockets, name, kind):
    """Pick a node socket by name and type (Random Value and similar nodes repeat names per data type)."""
    c = [x for x in sockets if x.name == name and x.type == kind]
    c = [x for x in c if getattr(x, "enabled", True)] or c
    return c[0] if c else sockets[name]


PEBBLE_COLS = ((0.0, (0.55, 0.17, 0.11)), (0.35, (0.74, 0.44, 0.34)), (0.6, (0.80, 0.78, 0.74)), (0.8, (0.33, 0.28, 0.28)))


def _pebble_mat():
    """Pebble material whose colour comes from the per-instance 'pcol' attribute (0..1) through a constant ramp."""
    m = bpy.data.materials.get("pebble_var")
    if m:
        return m
    m = bpy.data.materials.new("pebble_var"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.7
    at = N.new("ShaderNodeAttribute"); at.attribute_type = "INSTANCER"; at.attribute_name = "pcol"
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].position = PEBBLE_COLS[0][0]; cr.elements[0].color = (*PEBBLE_COLS[0][1], 1)
    cr.elements[1].position = PEBBLE_COLS[1][0]; cr.elements[1].color = (*PEBBLE_COLS[1][1], 1)
    for p, c in PEBBLE_COLS[2:]:
        e = cr.elements.new(p); e.color = (*c, 1)
    L.new(at.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def ballast(name, y0, y1, width=3.2, density=140, seed=3, z=0.0, x=0.0, pebbles=True, radius=0.032,
            tint=(1.0, 0.62, 0.52), tint_mix=0.45):
    """Gravel bed: a base plane plus (pebbles=True) geometry-node scattered pebbles in reds/creams/greys.
    Small pebbles are dense, so scatter only close-up patches: ballast("PebA", y0, y1, density=700)."""
    base = plane(name, (x, (y0 + y1) / 2, z), (width, y1 - y0), tex_mat("ballast_tex", "rocky_gravel", 0.6, tint, tint_mix))
    bpy.ops.object.transform_apply(scale=True)  # scatter density/size must be in metres
    if not pebbles:
        return base
    peb = _pebble_mat()
    ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.inputs["Density"].default_value = density
    dist.inputs["Seed"].default_value = seed
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = radius; ico.inputs["Subdivisions"].default_value = 1
    inst = N.new("GeometryNodeInstanceOnPoints")
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT_VECTOR"
    rs.inputs["Min"].default_value = (0.6, 0.6, 0.4); rs.inputs["Max"].default_value = (1.5, 1.3, 0.8)
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    rr.inputs["Min"].default_value = (0, 0, 0); rr.inputs["Max"].default_value = (3.14, 3.14, 3.14)
    rc = N.new("FunctionNodeRandomValue"); rc.data_type = "FLOAT"
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "POINT"
    st.inputs["Name"].default_value = "pcol"
    setm = N.new("GeometryNodeSetMaterial"); setm.inputs["Material"].default_value = peb
    join = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs[0], dist.inputs["Mesh"]); L.new(dist.outputs["Points"], st.inputs["Geometry"])
    L.new(_sock(rc.outputs, "Value", "VALUE"), st.inputs["Value"])
    L.new(st.outputs["Geometry"], inst.inputs["Points"])
    L.new(ico.outputs["Mesh"], inst.inputs["Instance"])
    L.new(rs.outputs["Value"], inst.inputs["Scale"]); L.new(rr.outputs["Value"], inst.inputs["Rotation"])
    L.new(inst.outputs["Instances"], setm.inputs["Geometry"])
    L.new(gi.outputs[0], join.inputs[0]); L.new(setm.outputs[0], join.inputs[0])
    L.new(join.outputs[0], go.inputs[0])
    mod = base.modifiers.new("gn", "NODES"); mod.node_group = ng
    return base


def _rail_piece(name, x, yc, seg, z, rail, top):
    """One rail length: I-section body, foot, bright worn top strip. Joined into one object."""
    parts = [box(name, (x, yc, z + 0.22), (0.07, seg, 0.15), rail),
             box(name + "_foot", (x, yc, z + 0.14), (0.15, seg, 0.03), rail),
             box(name + "_top", (x, yc, z + 0.3), (0.045, seg, 0.01), top)]
    return join(parts, name)


def join(objs, name=None):
    """Merge mesh objects into one (keeps per-face materials). Returns the joined object."""
    objs = [o for o in objs if o and o.type == "MESH"]
    if not objs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if name:
        o.name = name
    return o


def track(name="Track", x=0.0, y0=-60, y1=300, gauge=1.435, tie_step=0.58, z=0.0, rail_mat=None, gaps_every=None, pebbles=False,
          gap=0.07):
    """Rails + ties + ballast bed. gaps_every=metres gives visible expansion joints (gap metres wide).
    pebbles=True scatters pebbles along the whole line (dense: prefer separate ballast() close-up patches)."""
    rail = rail_mat or mat("rail", (0.50, 0.22, 0.10), rough=0.55, metal=0.3)
    top = mat("rail_top", (0.78, 0.72, 0.68), rough=0.25, metal=0.8)
    tie = ground_mat("tie_wood", (0.20, 0.15, 0.13), (0.34, 0.27, 0.23), 12)
    objs = []
    for side in (-1, 1):
        xx = x + side * gauge / 2
        if gaps_every:
            n = int(math.ceil((y1 - y0) / gaps_every))
            seg = gaps_every - gap
            r = _rail_piece(f"{name}_rail{side}", xx, y0 + seg / 2, seg, z, rail, top)
            # array of identical lengths (object scale is applied by join, so offsets are metres)
            arr = r.modifiers.new("arr", "ARRAY"); arr.count = n
            arr.use_relative_offset = False; arr.use_constant_offset = True; arr.constant_offset_displace = (0, gaps_every, 0)
            objs.append(r)
        else:
            objs.append(_rail_piece(f"{name}_rail{side}", xx, (y0 + y1) / 2, y1 - y0, z, rail, top))
    t = box(f"{name}_tie", (x, y0, z + 0.09), (2.5, 0.24, 0.16), tie)
    arr = t.modifiers.new("arr", "ARRAY"); arr.count = int((y1 - y0) / tie_step)
    arr.use_relative_offset = False; arr.use_constant_offset = True
    # array offset is in local space of a scaled cube: convert metres -> local units
    arr.constant_offset_displace = (0, tie_step / t.scale.y, 0)
    objs.append(t)
    objs.append(ballast(f"{name}_ballast", y0, y1, z=z, x=x, pebbles=pebbles))
    return objs


def locomotive(name="Loco", loc=(0, 40, 0), facing=-1, body=(0.08, 0.09, 0.12), trim=(0.75, 0.12, 0.1), smoke=True):
    """Chunky toon steam loco; facing=-1 points its nose toward -Y."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    root.location = loc
    blk = mat("loco_black", body, rough=0.35, metal=0.4)
    red = mat("loco_red", trim, rough=0.4)
    brass = mat("brass", (0.85, 0.62, 0.2), rough=0.25, metal=1.0)
    lamp = mat("lamp", (1, 0.9, 0.6), emit=25)
    f = facing
    parts = [
        cyl("boiler", (0, 0.5 * f, 1.95), 1.12, 4.2, blk, rot=(R(90), 0, 0)),
        cyl("band1", (0, -0.6 * f, 1.95), 1.15, 0.12, brass, rot=(R(90), 0, 0)),
        cyl("band2", (0, 1.0 * f, 1.95), 1.15, 0.12, brass, rot=(R(90), 0, 0)),
        cyl("smokebox", (0, 2.45 * f, 1.95), 1.16, 0.35, red, rot=(R(90), 0, 0)),
        sphere("bell", (0, -0.6 * f, 3.25), 0.28, brass, seg=16),
        box("cab", (0, -2.4 * f, 2.2), (2.4, 2.0, 2.6), blk),
        box("cabroof", (0, -2.4 * f, 3.6), (2.7, 2.3, 0.18), red),
        box("frame", (0, 0, 0.75), (2.0, 7.0, 0.5), red),
        cyl("stack", (0, 2.0 * f, 3.4), 0.32, 1.4, blk),
        cyl("stacktop", (0, 2.0 * f, 4.15), 0.45, 0.25, blk),
        cyl("dome", (0, 0.2 * f, 2.95), 0.35, 0.5, brass),
        cyl("lampbody", (0, 2.75 * f, 3.25), 0.34, 0.55, blk, rot=(R(90), 0, 0)),
        cyl("lamp", (0, 3.05 * f, 3.25), 0.27, 0.05, lamp, rot=(R(90), 0, 0)),
        box("pilot", (0, 3.4 * f, 0.55), (2.0, 0.8, 0.6), red, rot=(R(-25) * f, 0, 0)),
    ]
    for i in range(3):
        for s in (-1, 1):
            parts.append(cyl("wheel", (s * 1.05, (1.2 - i * 1.3) * f, 0.75), 0.62, 0.2, red, rot=(0, R(90), 0)))
    if smoke:
        sm = mat("smoke", (0.04, 0.035, 0.04), rough=1.0)
        for k in range(6):
            s = sphere(f"smoke{k}", (0, 2.0 * f + k * 0.2, 4.6 + k * 1.1), 0.6 + k * 0.35, sm, seg=16)
            parts.append(s)
    for p in parts:
        p.parent = root
        p.location = p.location  # already local because root is at origin during build
    root.location = loc
    lt = bpy.data.lights.new(name + "_beam", "SPOT"); lt.energy = 3000; lt.spot_size = R(40); lt.color = (1, 0.85, 0.55)
    lo = bpy.data.objects.new(name + "_beam", lt); lo.parent = root; lo.location = (0, 3.0 * f, 2.9)
    lo.rotation_euler = (R(90) * -f, 0, 0) if f == 1 else (R(90), 0, R(180))
    bpy.context.scene.collection.objects.link(lo)
    return root


def flatcar(name, loc, color, parent=None, length=6.0):
    """Simple freight car (coloured body on a dark frame with 4 wheels). loc is local to parent if given."""
    blk = mat("loco_black", (0.08, 0.09, 0.12), rough=0.35, metal=0.4)
    body = mat(name + "_body", color, rough=0.5)
    x, y, z = loc
    parts = [box(name + "_frame", (x, y, z + 0.6), (2.2, length - 0.4, 0.4), blk),
             box(name + "_body", (x, y, z + 1.3), (2.6, length, 1.0), body)]
    for sy in (-1, 1):
        for sx in (-1, 1):
            parts.append(cyl(name + "_wheel", (x + sx * 1.0, y + sy * (length / 2 - 1.1), z + 0.45), 0.45, 0.2, blk, rot=(0, R(90), 0)))
    o = join(parts, name)
    if parent is not None:  # built around loc as parent-local coordinates
        l0 = o.location.copy()
        o.parent = parent
        o.matrix_parent_inverse.identity()
        o.location = l0
    return o


def lattice_tower(name, loc, height, width=6.0, m=None, step=3.0, joined=False):
    """Steel lattice trestle tower (4 legs + X bracing), base at loc z, top at loc z+height.
    joined=True merges the pieces into one mesh object (returned as a one-item list)."""
    steel = m or mat("steel", (0.22, 0.22, 0.25), rough=0.5, metal=0.7)
    x, y, z = loc
    hw = width / 2
    objs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(box(f"{name}_leg", (x + sx * hw, y + sy * hw, z + height / 2), (0.35, 0.35, height), steel))
    n = int(height / step)
    for i in range(n + 1):
        zz = z + i * step
        for sy in (-1, 1):
            objs.append(box(f"{name}_h", (x, y + sy * hw, zz), (width, 0.18, 0.18), steel))
        for sx in (-1, 1):
            objs.append(box(f"{name}_h", (x + sx * hw, y, zz), (0.18, width, 0.18), steel))
        if i < n:
            diag = math.hypot(width, step)
            ang = math.atan2(step, width)
            for sy in (-1, 1):
                objs.append(box(f"{name}_d", (x, y + sy * hw, zz + step / 2), (diag, 0.12, 0.12), steel, rot=(0, -ang, 0)))
                objs.append(box(f"{name}_d", (x, y + sy * hw, zz + step / 2), (diag, 0.12, 0.12), steel, rot=(0, ang, 0)))
    if joined:
        return [join(objs, name)]
    return objs


def truss_bridge(name, x0, x1, y, z, arch=12.0, m=None):
    """Long steel span across X from x0..x1 at deck height z, with an arched railing truss."""
    steel = m or mat("steel", (0.22, 0.22, 0.25), rough=0.5, metal=0.7)
    L = x1 - x0
    objs = [box(f"{name}_deck", ((x0 + x1) / 2, y, z), (L, 6, 0.8), steel)]
    n = int(L / 4)
    for i in range(n + 1):
        xx = x0 + i * L / n
        t = (xx - x0) / L
        h = 2 + arch * 4 * t * (1 - t)
        for s in (-1, 1):
            objs.append(box(f"{name}_v", (xx, y + s * 3, z + h / 2), (0.15, 0.15, h), steel))
    for s in (-1, 1):
        prev = None
        for i in range(n + 1):
            t = i / n
            p = Vector((x0 + t * L, y + s * 3, z + 2 + arch * 4 * t * (1 - t)))
            if prev is not None:
                mid = (p + prev) / 2
                d = p - prev
                objs.append(box(f"{name}_a", mid, (d.length + 0.1, 0.25, 0.25), steel, rot=(0, -math.atan2(d.z, d.x), 0)))
            prev = p
    return objs


def segment(name, a, b, thick, m):
    """Box beam from point a to point b (square section)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    rot = Vector((0, 1, 0)).rotation_difference(d.normalized()).to_euler()
    return box(name, (a + b) / 2, (thick, d.length, thick), m, rot=tuple(rot))


def crane(name, loc, height=10, boom=9, m=None, lattice=False, heading=90.0, elev=55.0, load=True):
    """Derrick crane. lattice=False keeps the old stick crane (boom toward +Y).
    lattice=True: mast, twin-rail lattice boom pointing at heading (deg in XY, 0 = +X, 90 = +Y) raised elev deg,
    stay cables from the mast top to the tip, hook cable and a load of four stacked rails."""
    steel = m or mat("crane_steel", (0.15, 0.13, 0.12), rough=0.5, metal=0.6)
    x, y, z = loc
    if lattice:
        cab = mat("cable", (0.05, 0.05, 0.05))
        h, e = math.radians(heading), math.radians(elev)
        u = Vector((math.cos(e) * math.cos(h), math.cos(e) * math.sin(h), math.sin(e)))
        p = Vector((-math.sin(h), math.cos(h), 0))
        foot = Vector((x, y, z + height * 0.35))
        top = Vector((x, y, z + height))
        tip = foot + u * boom
        objs = [box(f"{name}_mast", (x, y, z + height / 2), (0.5, 0.5, height), steel)]
        for sd in (-1, 1):
            objs.append(segment(f"{name}_rail", foot + p * 0.35 * sd, tip + p * 0.35 * sd, 0.18, steel))
        t = 1.2
        while t < boom:
            c = foot + u * t
            objs.append(segment(f"{name}_rung", c - p * 0.35, c + p * 0.35, 0.1, steel))
            objs.append(segment(f"{name}_diag", c - p * 0.35, foot + u * (t - 1.2) + p * 0.35, 0.08, steel))
            t += 1.2
        for sd in (-1, 1):
            objs.append(segment(f"{name}_stay", top, tip + p * 0.35 * sd, 0.05, cab))
        objs = [join(objs, name)]
        if load:
            objs.append(segment(f"{name}_hook", tip, tip - Vector((0, 0, 6.5)), 0.05, cab))
            railm = mat("rail_load", (0.45, 0.25, 0.15), 0.4, 0.6)
            for k in range(4):
                c = tip - Vector((0, 0, 6.6 + k * 0.13))
                off = p * ((k % 2) * 0.14 - 0.07)
                objs.append(segment(f"{name}_load", c + off - p * 0.0 - u.to_2d().to_3d().normalized() * 1.5,
                                    c + off + u.to_2d().to_3d().normalized() * 1.5, 0.12, railm))
        return objs
    objs = [box(f"{name}_mast", (x, y, z + height / 2), (0.3, 0.3, height), steel)]
    objs.append(box(f"{name}_boom", (x, y + boom / 2 * 0.8, z + height + boom * 0.3), (0.25, boom, 0.25), steel, rot=(R(35), 0, 0)))
    objs.append(box(f"{name}_cable", (x, y + boom * 0.78, z + height - 1.5), (0.04, 0.04, 6), mat("cable", (0.05, 0.05, 0.05))))
    objs.append(box(f"{name}_load", (x, y + boom * 0.78, z + height - 4.8), (2.4, 0.3, 0.3), mat("rail", (0.35, 0.3, 0.28), 0.35, 0.9)))
    return objs


def scatter(target, sources, density=0.02, seed=0, scale=(0.6, 1.4), z=0.0, name=None):
    """Geometry-nodes scatter of random picks from `sources` (objects, hidden from render) over a mesh plane.
    density = instances per square metre (target scale is applied first so this is in metres)."""
    bpy.ops.object.select_all(action="DESELECT"); target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    col = bpy.data.collections.new((name or target.name) + "_src")
    bpy.context.scene.collection.children.link(col)
    for o in sources:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    lc = bpy.context.view_layer.layer_collection.children[col.name]
    lc.exclude = True  # sources are not rendered themselves
    ng = bpy.data.node_groups.new((name or target.name) + "_scatter", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.inputs["Density"].default_value = density
    dist.inputs["Seed"].default_value = seed
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    ci.transform_space = "ORIGINAL"
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.inputs["Pick Instance"].default_value = True
    ri = N.new("FunctionNodeRandomValue"); ri.data_type = "INT"
    _sock(ri.inputs, "Min", "INT").default_value = 0; _sock(ri.inputs, "Max", "INT").default_value = len(sources) - 1
    ri.inputs["Seed"].default_value = seed + 1
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    _sock(rs.inputs, "Min", "VALUE").default_value = scale[0]; _sock(rs.inputs, "Max", "VALUE").default_value = scale[1]
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    rr.inputs["Min"].default_value = (0, 0, 0); rr.inputs["Max"].default_value = (0, 0, 6.283)
    tr = N.new("GeometryNodeTranslateInstances"); tr.inputs["Translation"].default_value = (0, 0, z)
    join_ = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs[0], dist.inputs["Mesh"]); L.new(dist.outputs["Points"], inst.inputs["Points"])
    L.new(ci.outputs[0], inst.inputs["Instance"]); L.new(_sock(ri.outputs, "Value", "INT"), inst.inputs["Instance Index"])
    L.new(_sock(rs.outputs, "Value", "VALUE"), inst.inputs["Scale"]); L.new(_sock(rr.outputs, "Value", "VECTOR"), inst.inputs["Rotation"])
    L.new(inst.outputs[0], tr.inputs[0])
    L.new(gi.outputs[0], join_.inputs[0]); L.new(tr.outputs[0], join_.inputs[0])
    L.new(join_.outputs[0], go.inputs[0])
    mod = target.modifiers.new("scatter", "NODES"); mod.node_group = ng
    return target


def mesa(name, loc, w, d, h, colors=None):
    o = box(name, (loc[0], loc[1], loc[2] + h / 2), (w, d, h), strata_mat("strata_mesa", colors or ((0.75, 0.3, 0.12), (0.9, 0.5, 0.25), (0.65, 0.22, 0.1))))
    return o


def billboard(name, img_path, loc, height, cam, sequence=None, emit=1.0, full_face=False):
    """Upright image plane (feet at loc) that turns to face the camera around Z.
    sequence=(frame_count, start_frame, cyclic) uses img_path as the first file of a numbered sequence."""
    img = bpy.data.images.load(img_path)
    ratio = img.size[0] / max(1, img.size[1])
    bpy.ops.mesh.primitive_plane_add(location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    o.scale = (height * ratio / 2, height / 2, 1)
    o.rotation_euler = (R(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    for v in o.data.vertices:
        v.co.z += height / 2  # feet at origin
    o.location = loc
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
    tex = N.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Linear"
    if sequence:
        img.source = "SEQUENCE"
        tex.image_user.frame_duration = sequence[0]
        tex.image_user.frame_start = sequence[1]
        tex.image_user.use_cyclic = sequence[2]
        tex.image_user.use_auto_refresh = True
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = emit
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(tex.outputs["Color"], em.inputs["Color"])
    L.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    o.data.materials.append(m)
    if full_face:
        c = o.constraints.new("DAMPED_TRACK"); c.target = cam; c.track_axis = "TRACK_NEGATIVE_Y"
    else:
        c = o.constraints.new("LOCKED_TRACK"); c.target = cam; c.track_axis = "TRACK_NEGATIVE_Y"; c.lock_axis = "LOCK_Z"
    return o


def text_plane(name, png, loc, width, rot=(R(90), 0, 0), emit=1.0):
    img = bpy.data.images.load(png)
    h = width * img.size[1] / img.size[0]
    o = plane(name, loc, (width, h), bpy.data.materials.new(name + "_m"), rot=rot)
    m = o.data.materials[0]; m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = img
    L.new(t.outputs["Color"], b.inputs["Base Color"]); L.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit
    return o


def haze_box(name, center, size, color=(0.15, 0.35, 1.0), density=0.004, emit=0.0):
    """Coloured fog volume (EEVEE volumetrics) for depth: deep gorges, distant valleys."""
    o = box(name, center, size, bpy.data.materials.new(name + "_m"))
    m = o.data.materials[0]; m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    v = N.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*color, 1); v.inputs["Density"].default_value = density
    if emit:
        v.inputs["Emission Color"].default_value = (*color, 1); v.inputs["Emission Strength"].default_value = emit
    out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
    L.new(v.outputs[0], out.inputs["Volume"])
    return o


# ------------------------------------------------------------------ camera
def camera(lens=24):
    d = bpy.data.cameras.new("Cam"); d.lens = lens; d.clip_end = 3000; d.clip_start = 0.05
    o = bpy.data.objects.new("Cam", d); bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    tgt = bpy.data.objects.new("CamTarget", None); bpy.context.scene.collection.objects.link(tgt)
    c = o.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o, tgt


def key_cam(cam, tgt, frame, pos, look, lens=None, roll=0.0, interp="BEZIER"):
    cam.location = pos; cam.keyframe_insert("location", frame=frame)
    tgt.location = look; tgt.keyframe_insert("location", frame=frame)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=frame)
    cam.rotation_euler = (0, 0, 0)
    for o in (cam, tgt):
        ad = o.animation_data
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(kp.co.x) == frame:
                        kp.interpolation = interp


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return action.fcurves
    out = []  # Blender 5 layered actions
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


def key_obj(o, frame, loc=None, rot=None, scale=None, interp="BEZIER"):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=frame)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        o.scale = scale; o.keyframe_insert("scale", frame=frame)
    if interp != "BEZIER" and o.animation_data and o.animation_data.action:
        for fc in _fcurves(o.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == frame:
                    kp.interpolation = interp
