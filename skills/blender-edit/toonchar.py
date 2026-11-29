"""Flat cartoon characters (round head, stick limbs, vest) as transparent PNGs for 3D billboards.

    from toonchar import Char, draw
    img = draw(Char(hat="newsboy", vest=(38,180,160)), pose={"arm_l": -40, "arm_r": 30, "kneel": 0.0}, face="smug")
    img.save("worker.png")

All coordinates are in a 1000 x 2080 design box (the old 1000 x 1800 box shifted down by Y0=280 so tall hats fit);
output is supersampled then downscaled, so lines stay clean. Feet sit near the bottom edge (y 1980 of 2080);
place the plane's origin there. Billboards made from the old 1800-high canvas need height * 2080/1800 to keep body size.

Faces: smug, neutral, wink, grin, happy, worried, shock, angry, flinch.
Pose keys: see draw().
"""
from dataclasses import dataclass, field
import math
from PIL import Image, ImageDraw

INK = (34, 30, 36, 255)
SKIN = (250, 250, 248, 255)


@dataclass
class Char:
    hat: str = "newsboy"          # newsboy | bowler | tophat | none
    hat_color: tuple = (60, 85, 150)
    vest: tuple = (40, 182, 160)  # torso colour
    shirt: tuple = (70, 64, 66)   # sleeves/undershirt
    scarf: tuple = (220, 40, 50)  # bandana / tie; None for none
    hair: tuple = (120, 78, 48)   # None = bald (hat covers)
    body: str = "vest"            # vest | suit
    head_tint: tuple = None       # e.g. (150,70,190) for "face goes purple"
    monocle: bool = False
    extras: dict = field(default_factory=dict)  # plaid=(r,g,b) lines on the vest; sash=True / chain=True on suits


S = 4  # supersample


def _p(x, y):
    return (x * S, y * S)


def _line(d, pts, w, fill=INK):
    d.line([_p(*q) for q in pts], fill=fill, width=int(w * S), joint="curve")
    for q in (pts[0], pts[-1]):
        r = w * S / 2
        d.ellipse([q[0] * S - r, q[1] * S - r, q[0] * S + r, q[1] * S + r], fill=fill)


def _ellipse(d, cx, cy, rx, ry, fill, outline=INK, w=7):
    d.ellipse([_p(cx - rx, cy - ry), _p(cx + rx, cy + ry)], fill=fill, outline=outline, width=int(w * S))


def _limb_pts(x0, y0, length, ang_deg, bend=0.0):
    a = math.radians(ang_deg)
    mx, my = x0 + math.sin(a) * length * 0.5, y0 + math.cos(a) * length * 0.5
    a2 = a + math.radians(bend)
    return mx, my, mx + math.sin(a2) * length * 0.5, my + math.cos(a2) * length * 0.5


def _limb(d, x0, y0, length, ang_deg, bend=0.0, w=15, hand=None):
    """Stick limb from (x0,y0) pointing down rotated by ang (deg, + = to the right). bend curls the lower half.
    hand=radius draws a filled hand circle at the end."""
    mx, my, ex, ey = _limb_pts(x0, y0, length, ang_deg, bend)
    _line(d, [(x0, y0), (mx, my), (ex, ey)], w)
    if hand:
        _ellipse(d, ex, ey, hand, hand, SKIN, w=5)
    return ex, ey


def _rot(px, py, ox, oy, deg):
    """Rotate a point about (ox,oy) by deg (+ = clockwise on screen, i.e. the top leans right)."""
    a = math.radians(deg)
    dx, dy = px - ox, py - oy
    return ox + dx * math.cos(a) - dy * math.sin(a), oy + dx * math.sin(a) + dy * math.cos(a)


def _face(d, face, cx, cy, k=1.0, look=1):
    """k = head radius / 225 (scales the features); look = +1 pupils toward the right, -1 left, 0 centred."""
    def P(x, y):
        return (cx + x * k, cy + y * k)
    WH = (255, 255, 255, 255)
    ex = 80
    for side in (-1, 1):
        x = side * ex
        if face in ("worried", "shock"):
            _ellipse(d, *P(x, -10), 32 * k, 32 * k, WH, w=7)
            _ellipse(d, *P(x + side * 2, -8), 10 * k, 10 * k, INK, w=0)
            if face == "worried":
                _line(d, [P(x - 26, -62 - side * 8), P(x + 26, -62 + side * 8)], 9 * k)
        elif face == "angry":
            _line(d, [P(x - 32, -40 + side * -14), P(x + 32, -40 + side * 14)], 10 * k)
            _ellipse(d, *P(x, -8), 11 * k, 11 * k, INK, w=0)
        elif face == "happy":
            d.arc([_p(*P(x - 28, -36)), _p(*P(x + 28, 4))], 200, 340, fill=INK, width=int(10 * k * S))
        elif face == "flinch":  # ">" (left eye) and "<" (right eye), squeezed shut
            s = -side
            _line(d, [P(x - s * 17, -34), P(x + s * 17, -10), P(x - s * 17, 14)], 10 * k)
        elif face in ("wink", "grin") and side == 1:
            _line(d, [P(x - 30, -10), P(x + 30, -16)], 11 * k)
            _line(d, [P(x + 26, -16), P(x + 42, -32)], 8 * k)  # crow's foot
        else:  # smug / neutral (and the open eye of wink/grin): heavy lid line + pupil, looking sideways
            _line(d, [P(x - 40, -18), P(x + 40, -24)], 11 * k)
            px = x + 8 * look
            d.chord([_p(*P(px - 16, -24)), _p(*P(px + 16, 14))], 0, 180, fill=INK)
            if side == 1 and face in ("smug", "neutral"):  # one raised brow, tilted ~12 deg
                _line(d, [P(x - 26, -52), P(x + 26, -63)], 10 * k)
    # mouth
    if face == "happy":
        d.chord([_p(*P(-46, 30)), _p(*P(46, 92))], 0, 180, fill=INK)
        d.chord([_p(*P(-36, 34)), _p(*P(36, 62))], 0, 180, fill=WH)
    elif face in ("wink", "grin"):
        d.chord([_p(*P(-60, 20)), _p(*P(60, 112))], 0, 180, fill=INK)
        d.rectangle([_p(*P(-48, 66)), _p(*P(48, 84))], fill=WH)
        for tx in (-16, 16):
            _line(d, [P(tx, 66), P(tx, 84)], 5 * k)
    elif face == "worried":
        d.arc([_p(*P(-26, 52)), _p(*P(26, 86))], 200, 340, fill=INK, width=int(8 * k * S))
    elif face == "angry":
        d.chord([_p(*P(-30, 48)), _p(*P(30, 92))], 180, 360, fill=INK)
    elif face == "shock":
        _ellipse(d, *P(0, 66), 22 * k, 28 * k, INK, w=0)
    elif face == "flinch":  # gritted teeth
        d.rounded_rectangle([_p(*P(-56, 42)), _p(*P(56, 92))], radius=int(18 * k * S), fill=WH, outline=INK, width=int(9 * k * S))
        _line(d, [P(-48, 67), P(48, 67)], 5 * k)
        for tx in (-26, 0, 26):
            _line(d, [P(tx, 46), P(tx, 88)], 5 * k)
    else:  # smirk
        d.arc([_p(*P(5, 34)), _p(*P(75, 74))], 10, 120, fill=INK, width=int(10 * k * S))


def _hat(d, c: Char, cx, cy, r, img=None, pop=0.0, facing=1):
    """Draw the hat. The newsboy cap goes on its own rotated layer composited into img."""
    top = cy - r
    if c.hat == "newsboy" and img is not None:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        y0, y1 = top - r * 0.55, top + r * 0.75
        hw = r * 1.12
        ymid = (y0 + y1) / 2
        dl.chord([_p(cx - hw, y0), _p(cx + hw, y1)], 180, 360, fill=(240, 244, 250, 255))
        n = 11
        for i in range(n):  # stripes following the dome curve
            if i % 2:
                continue
            xs = cx - hw + 2 * hw * (i + 0.5) / n
            kk = abs(xs - cx) / hw
            h = math.sqrt(max(0, 1 - kk * kk)) * (ymid - y0)
            _line(dl, [(xs, ymid - h * 0.9), (xs + (xs - cx) * 0.05, ymid - 6)], 20, fill=c.hat_color + (255,))
        dl.chord([_p(cx - hw, y0), _p(cx + hw, y1)], 180, 360, fill=None, outline=INK, width=int(10 * S))
        _ellipse(dl, cx + facing * r * 0.78, ymid + r * 0.02, r * 0.55, r * 0.13, c.hat_color + (255,), w=8)  # short brim
        _ellipse(dl, cx, y0 + r * 0.02, 14, 10, c.hat_color + (255,), w=6)  # button
        ang = (-8 - pop * 25) * facing  # + = clockwise on screen
        layer = layer.rotate(-ang, resample=Image.BICUBIC, center=(cx * S, ymid * S))
        if pop:
            layer = layer.transform(layer.size, Image.AFFINE, (1, 0, 0, 0, 1, pop * 0.6 * r * S), resample=Image.BICUBIC)
        img.alpha_composite(layer)
    elif c.hat == "newsboy":
        d.chord([_p(cx - r * 0.98, top - r * 0.30), _p(cx + r * 0.98, top + r * 0.62)], 180, 360, fill=(240, 244, 250, 255), outline=INK, width=int(10 * S))
    elif c.hat == "bowler":
        hc = c.hat_color + (255,)
        d.chord([_p(cx - r * 0.78, top - r * 0.62), _p(cx + r * 0.78, top + r * 0.62)], 180, 360, fill=hc, outline=INK, width=int(8 * S))
        d.rectangle([_p(cx - r * 0.74, top - r * 0.12), _p(cx + r * 0.74, top - r * 0.01)], fill=(45, 30, 22, 255))
        d.rounded_rectangle([_p(cx - r * 1.02, top + r * 0.0), _p(cx + r * 1.02, top + r * 0.16)], radius=int(16 * S), fill=hc, outline=INK, width=int(7 * S))
    elif c.hat == "tophat":
        blk = (24, 24, 28, 255)
        d.rounded_rectangle([_p(cx - r * 0.66, top - r * 1.35), _p(cx + r * 0.66, top + r * 0.06)], radius=int(12 * S), fill=blk, outline=INK, width=int(8 * S))
        d.rectangle([_p(cx - r * 0.66, top - r * 0.26), _p(cx + r * 0.66, top - r * 0.10)], fill=(232, 182, 40, 255))
        d.rounded_rectangle([_p(cx - r * 1.05, top - r * 0.04), _p(cx + r * 1.05, top + r * 0.12)], radius=int(14 * S), fill=blk, outline=INK, width=int(6 * S))


Y0 = 280                 # the old 1800-high design box sits this far down the canvas
W_DES, H_DES = 1000, 2080


def draw(c: Char, pose=None, face="smug", size=(500, 1040)):
    """pose keys:
    arm_l, arm_r (deg from hanging, + = toward the right), arm_l_bend, arm_r_bend,
    leg_l, leg_r, leg_l_bend, leg_r_bend (bend curls the shin), kneel 0..1 (shortens the legs),
    lean (deg, torso rotated about the hip, + = toward the right; the head stays upright),
    head_scale, tilt (whole figure), hat_pop 0..1, look (-1/0/1 pupils), cx (horizontal centre),
    saw (bool) + saw_ph (-1..1 slide) + sparks (bool).
    The hip height is solved so the lowest foot lands on the ground line."""
    pose = pose or {}
    W, H = W_DES, H_DES
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    kneel = pose.get("kneel", 0.0)
    hs = pose.get("head_scale", 1.0)
    lean = pose.get("lean", 0.0)
    torso_len = 430
    cx = pose.get("cx", 500 - 0.5 * math.sin(math.radians(lean)) * torso_len)
    leg_len = 800 - kneel * 380
    foot_y = H - 100
    legs = []
    for side, key in ((-1, "leg_l"), (1, "leg_r")):
        ang = pose.get(key, side * 4)
        legs.append((side, ang, pose.get(key + "_bend", 0.0)))
    hip_y = foot_y - max(_limb_pts(0, 0, leg_len, a_, b_)[3] for _, a_, b_ in legs)
    for side, ang, bend in legs:
        ex, ey = _limb(d, cx + side * 40, hip_y, leg_len, ang, bend, w=15)
        fdir = 1 if lean > 0 else (-1 if lean < 0 else side)
        _line(d, [(ex, ey), (ex + fdir * 50, ey - 4)], 17)  # foot
    torso_top, torso_bot = hip_y - torso_len, hip_y + 30
    # torso, scarf and arms on their own layer, rotated about the hip when leaning
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)) if lean else img
    dl = ImageDraw.Draw(lay)
    tw = 128
    if c.body == "suit":
        dl.rounded_rectangle([_p(cx - tw, torso_top), _p(cx + tw, torso_bot)], radius=int(110 * S), fill=(26, 26, 32, 255), outline=INK, width=int(10 * S))
        if c.extras.get("sash"):
            for k_, col in enumerate(((200, 30, 40), (245, 245, 245), (40, 60, 150))):
                o = (k_ - 1) * 20
                _line(dl, [(cx - tw + 26, torso_top + 70 + o), (cx + tw - 26, torso_bot - 110 + o)], 20, fill=col + (255,))
        if c.extras.get("chain"):
            dl.arc([_p(cx - 100, torso_top + 220), _p(cx + 40, torso_top + 330)], 10, 170, fill=(232, 182, 40, 255), width=int(9 * S))
    else:
        dl.rounded_rectangle([_p(cx - tw, torso_top), _p(cx + tw, torso_bot)], radius=int(100 * S), fill=c.vest + (255,), outline=INK, width=int(10 * S))
        plaid = c.extras.get("plaid")
        if plaid:
            for k_ in range(3):
                yy = torso_top + 120 + k_ * (torso_bot - torso_top - 180) / 2
                _line(dl, [(cx - tw + 16, yy), (cx + tw - 16, yy)], 7, fill=plaid + (255,))
                xx = cx - 64 + k_ * 64
                _line(dl, [(xx, torso_top + 40), (xx, torso_bot - 24)], 7, fill=plaid + (255,))
        else:
            sc = tuple(max(0, int(v * 0.5)) for v in c.vest) + (255,)
            for xo in (-55, 55):
                for k_ in range(8):
                    y = torso_top + 60 + k_ * (torso_bot - torso_top - 100) / 8
                    _line(dl, [(cx + xo, y), (cx + xo, y + 18)], 5, fill=sc)
            dl.rectangle([_p(cx - 108, torso_top + 250), _p(cx - 62, torso_top + 300)], outline=sc, width=int(5 * S))
            dl.rectangle([_p(cx + 62, torso_top + 250), _p(cx + 108, torso_top + 300)], outline=sc, width=int(5 * S))
    if c.scarf:
        dl.polygon([_p(cx - 70, torso_top + 10), _p(cx + 70, torso_top + 10), _p(cx, torso_top + 120)], fill=c.scarf + (255,), outline=INK)
        for k_ in range(4):
            _ellipse(dl, cx - 30 + k_ * 20, torso_top + 40 + (k_ % 2) * 20, 5, 5, (255, 255, 255, 255), w=0)
    hands = {}
    for side, key in ((-1, "arm_l"), (1, "arm_r")):
        ang = pose.get(key, side * 12)
        hands[key] = _limb(dl, cx + side * (tw - 10), torso_top + 90, 420, ang, pose.get(key + "_bend", -side * 10), w=15, hand=16)
    neck = (cx, torso_top)
    if lean:
        lay = lay.rotate(-lean, resample=Image.BICUBIC, center=(cx * S, hip_y * S))
        img.alpha_composite(lay)
        neck = _rot(cx, torso_top, cx, hip_y, lean)
        hands = {k_: _rot(*v, cx, hip_y, lean) for k_, v in hands.items()}
    if pose.get("saw"):  # frame hacksaw lying across the rail in front of him, sliding along its length
        ph = pose.get("saw_ph", 0.0)
        hx = (hands["arm_l"][0] + hands["arm_r"][0]) / 2 + 35 * ph
        hy = max(hands["arm_l"][1], hands["arm_r"][1])
        x0, x1 = hx - 250, hx + 370
        yb = hy + 26
        _line(d, [(x0, yb), (x1, yb + 20)], 8, fill=(170, 170, 180, 255))      # blade (about 2 deg)
        fr = (200, 95, 40, 255)
        _line(d, [(x0 + 10, yb - 80), (x1, yb - 60), (x1, yb + 20)], 12, fill=fr)  # bow
        _line(d, [(x0 + 10, yb - 80), (x0, yb)], 12, fill=fr)
        d.rounded_rectangle([_p(x0 - 72, yb - 70), _p(x0 + 6, yb - 8)], radius=int(20 * S), fill=fr, outline=INK, width=int(6 * S))
        for key in ("arm_l", "arm_r"):  # hands on top of the saw
            _ellipse(d, *hands[key], 16, 16, SKIN, w=5)
        if pose.get("sparks"):
            sx, sy = hx + 170, yb + 14
            for k_ in range(6):
                a = math.radians(-165 + k_ * 28)
                _line(d, [(sx + math.cos(a) * 22, sy + math.sin(a) * 22), (sx + math.cos(a) * 80, sy + math.sin(a) * 80)], 6,
                      fill=(255, 240, 150, 255))
    # head stays upright on the (rotated) neck
    r = 225 * hs
    hcx, hcy = neck[0], neck[1] - r * 0.9
    if c.hair and c.hat != "tophat":
        _ellipse(d, hcx - r * 0.55, hcy - r * 0.35, r * 0.55, r * 0.5, c.hair + (255,), w=8)
    if c.hair and c.hat == "tophat":  # grey side hair
        for side in (-1, 1):
            _ellipse(d, hcx + side * r * 0.85, hcy - r * 0.15, r * 0.25, r * 0.3, c.hair + (255,), w=7)
    head_fill = (c.head_tint + (255,)) if c.head_tint else SKIN
    _ellipse(d, hcx, hcy, r, r, head_fill, w=10)
    look = pose.get("look", 1)
    _face(d, face, hcx, hcy + 10 * hs, k=r / 225, look=look)
    if c.monocle:
        _ellipse(d, hcx - 80 * r / 225, hcy + 2, 40 * r / 225, 40 * r / 225, None, outline=(210, 170, 40, 255), w=7)
    _hat(d, c, hcx, hcy, r, img=img, pop=pose.get("hat_pop", 0.0), facing=1 if look >= 0 else -1)
    tilt = pose.get("tilt", 0)
    if tilt:
        img = img.rotate(tilt, resample=Image.BICUBIC, center=(500 * S, foot_y * S))
    return img.resize(size, Image.LANCZOS)


WORKER = Char()
TYCOON = Char(hat="tophat", body="suit", scarf=(200, 30, 40), hair=(170, 170, 175), monocle=True, extras={"sash": True, "chain": True})

if __name__ == "__main__":
    import sys, os
    out = sys.argv[1] if len(sys.argv) > 1 else "chars_test"
    os.makedirs(out, exist_ok=True)
    draw(WORKER, {"arm_l": -35, "arm_l_bend": 75, "arm_r": 35, "arm_r_bend": -75}, "smug").save(f"{out}/worker_stand.png")
    draw(WORKER, {"kneel": 0.55, "lean": 38, "leg_l": 62, "leg_l_bend": -118, "leg_r": 48, "leg_r_bend": -112}, "smug").save(f"{out}/worker_crouch.png")
    draw(WORKER, {}, "worried").save(f"{out}/worker_worried.png")
    draw(TYCOON, {"arm_l": -70, "arm_l_bend": -30, "arm_r": 75, "arm_r_bend": 30}, "grin").save(f"{out}/tycoon.png")
    print("ok")
