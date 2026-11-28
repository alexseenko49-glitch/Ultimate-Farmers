#!/usr/bin/env python3
"""Procedural pixel-art texture generator for the Ultimate Farmers mod.

Every texture listed in docs/ASSET_CONTRACT.md is drawn here from simple
shaded primitives (ellipses, profiles, leaves, lines) and written as RGBA PNG.
The output is deterministic: every texture uses its own fixed random seed.

Usage:  python3 tools/textures/generate_textures.py
"""
import colorsys
import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "ultimatefarmers")
TEX = os.path.join(ASSETS, "textures")


# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------
def C(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def clamp(v):
    return max(0, min(255, int(round(v))))


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (a[3],)


def alpha(c, a):
    return (c[0], c[1], c[2], a)


def _hue_toward(h, target, amt):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + max(-amt, min(amt, d))) % 1.0


def tone(c, dv=0.0, ds=0.0, target=None, amt=0.0):
    """Change value / saturation and nudge hue toward `target`."""
    r, g, b = [x / 255.0 for x in c[:3]]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if target is not None and s > 0.05:
        h = _hue_toward(h, target, amt)
    s = min(1.0, max(0.0, s * (1 + ds)))
    v = min(1.0, max(0.0, v * (1 + dv)))
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (clamp(r * 255), clamp(g * 255), clamp(b * 255), c[3])


def ramp(c):
    """4 shades: highlight, base, shadow, deep shadow (hue shifted)."""
    return [
        tone(c, 0.20, -0.18, 1 / 6, 0.025),
        c,
        tone(c, -0.22, 0.08, 0.66, 0.02),
        tone(c, -0.42, 0.12, 0.66, 0.035),
    ]


def dark(c, k=0.58):
    return tone(c, -k, 0.12, 0.70, 0.04)


# --------------------------------------------------------------------------
# lighting / drawing primitives
# --------------------------------------------------------------------------
_L = (-0.55, -0.65, 0.55)
_n = math.sqrt(sum(v * v for v in _L))
LX, LY, LZ = (_L[0] / _n, _L[1] / _n, _L[2] / _n)


def lambert(nx, ny):
    r2 = nx * nx + ny * ny
    if r2 >= 1.0:
        r = math.sqrt(r2)
        nx, ny, nz = nx / r, ny / r, 0.0
    else:
        nz = math.sqrt(1.0 - r2)
    return nx * LX + ny * LY + nz * LZ


def pick(pal, l, th=(0.80, 0.42, 0.02)):
    if l > th[0]:
        return pal[0]
    if l > th[1]:
        return pal[1]
    if l > th[2]:
        return pal[2]
    return pal[3]


def new(w, h=None):
    return Image.new("RGBA", (w, h if h else w), (0, 0, 0, 0))


def put(img, x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < img.size[0] and 0 <= y < img.size[1]:
        img.putpixel((x, y), c)


def opaque(img, x, y):
    x, y = int(x), int(y)
    if 0 <= x < img.size[0] and 0 <= y < img.size[1]:
        return img.getpixel((x, y))[3] > 0
    return False


def fill_fn(img, fn, box=None):
    w, h = img.size
    x0, y0, x1, y1 = box if box else (0, 0, w, h)
    px = img.load()
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            c = fn(x + 0.5, y + 0.5)
            if c:
                px[x, y] = c


def comp(base, layer):
    base.alpha_composite(layer)
    return base


def outline(img, mode="inner", color=None, k=0.55):
    """inner: darken opaque edge pixels; outer: add 1px ring outside."""
    w, h = img.size
    src = img.copy()
    sp = src.load()
    op = img.load()

    def o(x, y):
        return 0 <= x < w and 0 <= y < h and sp[x, y][3] > 0

    for y in range(h):
        for x in range(w):
            if mode == "inner":
                if sp[x, y][3] > 0 and not (o(x - 1, y) and o(x + 1, y) and o(x, y - 1) and o(x, y + 1)):
                    op[x, y] = color if color else dark(sp[x, y], k)
            else:
                if sp[x, y][3] == 0:
                    ns = [sp[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if o(x + dx, y + dy)]
                    if ns:
                        n = min(ns, key=lambda c: c[0] + c[1] + c[2])
                        op[x, y] = color if color else dark(n, k)
    return img


def ellipse(img, cx, cy, rx, ry, pal, wobble=None, tex=None, light_scale=1.0):
    def f(x, y):
        nx = (x - cx) / rx
        ny = (y - cy) / ry
        r = 1.0
        if wobble:
            r = wobble(math.atan2(ny, nx))
        if nx * nx + ny * ny <= r * r:
            c = pick(pal, lambert(nx / r * light_scale, ny / r * light_scale))
            if tex:
                c = tex(x, y, c)
            return c
        return None

    fill_fn(img, f, (int(cx - rx - 2), int(cy - ry - 2), int(cx + rx + 3), int(cy + ry + 3)))


def profile(img, cx, y0, y1, hw_fn, pal, tex=None, ny_bias=0.45):
    """Vertical body of revolution: half-width hw_fn(t) for t in 0..1."""
    w, h = img.size

    def f(x, y):
        if y < y0 or y > y1:
            return None
        t = (y - y0) / (y1 - y0)
        hw = hw_fn(t)
        dx = x - cx
        if hw <= 0 or abs(dx) > hw:
            return None
        nx = dx / (hw + 0.6)
        ny = max(-0.95, min(0.95, (t - ny_bias) * 1.7))
        c = pick(pal, lambert(nx, ny))
        if tex:
            c = tex(x, y, c, nx, t)
        return c

    fill_fn(img, f)


def leaf(img, x0, y0, ang, L, W, pal, vein=True, curve=0.0, power=0.7, tip=1.0):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def f(x, y):
        dx, dy = x - x0, y - y0
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        if u < 0 or u > L:
            return None
        t = u / L
        v -= curve * L * t * t
        hw = W * (math.sin(math.pi * min(1.0, t ** tip)) ** power)
        if abs(v) > hw:
            return None
        if vein and abs(v) < 0.45 and 0.08 < t < 0.85:
            return pal[2]
        side = v / (hw + 0.01)
        nxw = -side * sa * 0.85
        nyw = side * ca * 0.85
        return pick(pal, lambert(nxw, nyw), (0.6, 0.15, -0.3))

    r = int(L + W + 3)
    fill_fn(img, f, (int(x0 - r), int(y0 - r), int(x0 + r + 1), int(y0 + r + 1)))


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    l2 = vx * vx + vy * vy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / l2))
    qx, qy = ax + vx * t, ay + vy * t
    return math.hypot(px - qx, py - qy), t


def line(img, pts, width, color):
    """Polyline; color may be a callable(t_total, signed_side)->colour."""
    n = len(pts) - 1
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    box = (int(min(xs) - width - 1), int(min(ys) - width - 1), int(max(xs) + width + 2), int(max(ys) + width + 2))
    r = width / 2.0

    def f(x, y):
        best = None
        for i in range(n):
            d, t = _seg_dist(x, y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            if d <= r and (best is None or d < best[0]):
                ax, ay = pts[i]
                bx, by = pts[i + 1]
                side = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
                best = (d, (i + t) / n, side)
        if best is None:
            return None
        if callable(color):
            return color(best[1], best[2])
        return color

    fill_fn(img, f, box)


def curve_pts(x0, y0, x1, y1, bend_x=0.0, bend_y=0.0, steps=10):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        b = math.sin(math.pi * t)
        pts.append((x0 + (x1 - x0) * t + bend_x * b, y0 + (y1 - y0) * t + bend_y * b))
    return pts


def sphere(img, cx, cy, r, pal, hl=None):
    ellipse(img, cx, cy, r, r, pal)
    if hl:
        put(img, cx - r * 0.45, cy - r * 0.45, hl)


def rect(img, x, y, w, h, c):
    if w <= 0 or h <= 0:
        return
    ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=c)


# --------------------------------------------------------------------------
# palettes
# --------------------------------------------------------------------------
LEAF = ramp(C("#4E9A2E"))
LEAF_LIGHT = ramp(C("#74B83A"))
LEAF_DARK = ramp(C("#2F6E2A"))
STEM = ramp(C("#5C8F2A"))
RED = ramp(C("#D4261F"))
WOOD = ramp(C("#8B5A2B"))
OAK = ramp(C("#C69C5D"))
IRON = ramp(C("#C8CDD3"))
POT = ramp(C("#4C535C"))
GOLD = ramp(C("#E2B84A"))


# --------------------------------------------------------------------------
# food items
# --------------------------------------------------------------------------
def item_rice():
    img = new(32)
    burlap = ramp(C("#C9A56B"))
    sack = new(32)

    def body(x, y):
        nx, ny = (x - 16) / 11.0, (y - 21.5) / 8.5
        if y >= 12.5 and nx * nx + ny * ny <= 1:
            c = pick(burlap, lambert(nx, ny))
            ix, iy = int(x), int(y)
            if (ix + iy) % 4 == 0 or (ix - iy) % 4 == 0:
                c = tone(c, -0.09)
            return c
        return None

    fill_fn(sack, body)

    def flare(x, y):
        if 7.5 <= y < 13.5:
            hw = 5.5 + (13.5 - y) * 0.75
            if abs(x - 16) <= hw:
                c = pick(burlap, lambert((x - 16) / (hw + 1), -0.2))
                if (int(x) + int(y)) % 4 == 0:
                    c = tone(c, -0.09)
                return c
        return None

    fill_fn(sack, flare)
    outline(sack, "inner")
    comp(img, sack)

    grains = new(32)
    cream = ramp(C("#F1EDE0"))

    def mound(x, y):
        nx, ny = (x - 16) / 8.6, (y - 8.5) / 4.2
        if nx * nx + ny * ny <= 1 and y <= 10.5:
            c = pick(cream, lambert(nx, ny), (0.7, 0.25, -0.2))
            ix, iy = int(x), int(y)
            k = (ix * 3 + iy * 5) % 7
            if k == 0:
                c = C("#CFC8B4")
            elif k == 3:
                c = C("#FFFFFF")
            return c
        return None

    fill_fn(grains, mound)
    outline(grains, "inner", C("#A99F86"))
    comp(img, grains)

    rope = new(32)
    rp = ramp(C("#7A5230"))

    def r(x, y):
        if 12.5 <= y < 14.5 and abs(x - 16) <= 6.8:
            return rp[0] if (int(x) + int(y)) % 3 == 0 else rp[1]
        return None

    fill_fn(rope, r)
    put(rope, 22, 15, rp[1])
    put(rope, 23, 16, rp[2])
    put(rope, 22, 16, rp[0])
    outline(rope, "inner", rp[3])
    comp(img, rope)

    spill = new(32)
    for (x, y) in ((25, 28), (27, 29), (28, 27), (24, 30), (5, 29)):
        put(spill, x, y, C("#F6F3EA"))
        put(spill, x + 1, y, C("#DCD5C2"))
    outline(spill, "outer", C("#8E856E"))
    comp(img, spill)
    return img


def item_strawberry():
    img = new(32)
    body = new(32)
    pal = ramp(C("#D9232B"))

    def hw(t):
        if t < 0.3:
            return 10.5 * math.sqrt(max(0.0, 1 - ((t - 0.3) / 0.4) ** 2))
        return 10.5 * math.sqrt(max(0.0, 1 - ((t - 0.3) / 0.75) ** 2))

    profile(body, 16, 8.5, 29.5, hw, pal)
    outline(body, "inner")
    seed, seedsh = C("#F7DC6F"), C("#8E1A1E")
    for r_ in range(6):
        y = 12 + r_ * 3
        off = 0 if r_ % 2 == 0 else 1.5
        x = 4 + off
        while x < 29:
            ix, iy = int(x), y
            if all(opaque(body, ix + dx, iy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1, 2)):
                if body.getpixel((ix, iy)) != dark(body.getpixel((ix, iy))):
                    put(body, ix, iy, seed)
                    put(body, ix, iy + 1, seedsh)
            x += 3
    comp(img, body)

    lv = new(32)
    for ang, L in ((-168, 7), (-128, 6), (-52, 6), (-12, 7), (150, 5), (30, 5)):
        leaf(lv, 16, 9.5, ang, L, 2.3, LEAF, vein=False)
    line(lv, [(16, 10), (16.5, 6), (18, 3)], 2, STEM[1])
    outline(lv, "inner")
    comp(img, lv)
    return img


def draw_cabbage_head(img, cx, cy, rx, ry, outer=True):
    pale = ramp(C("#A6D47A"))
    mid = ramp(C("#7FBA52"))
    if outer:
        o = new(img.size[0], img.size[1])
        ellipse(o, cx, cy + ry * 0.05, rx * 1.12, ry * 1.06, ramp(C("#4F8F35")),
                wobble=lambda a: 1.0 + 0.06 * math.sin(a * 7))
        # outer leaf veins
        for ang in (-150, -115, -65, -30, 200, -20):
            a = math.radians(ang)
            line(o, curve_pts(cx, cy + ry * 0.9, cx + math.cos(a) * rx * 1.0, cy + math.sin(a) * ry * 1.0, 0, 0, 6),
                 1, C("#8CC56A"))
        outline(o, "inner")
        comp(img, o)
    l1 = new(img.size[0], img.size[1])
    ellipse(l1, cx - rx * 0.28, cy + ry * 0.02, rx * 0.66, ry * 0.86, mid)
    line(l1, curve_pts(cx - rx * 0.1, cy + ry * 0.8, cx - rx * 0.55, cy - ry * 0.55, -1, 0, 6), 1, mid[0])
    outline(l1, "inner")
    comp(img, l1)
    l2 = new(img.size[0], img.size[1])
    ellipse(l2, cx + rx * 0.22, cy - ry * 0.05, rx * 0.66, ry * 0.86, pale)
    line(l2, curve_pts(cx + rx * 0.05, cy + ry * 0.75, cx + rx * 0.45, cy - ry * 0.6, 1, 0, 6), 1,
         C("#D7EFB8"))
    outline(l2, "inner", dark(mid[1], 0.3))
    comp(img, l2)
    l3 = new(img.size[0], img.size[1])
    ellipse(l3, cx - rx * 0.05, cy - ry * 0.52, rx * 0.42, ry * 0.36, pale)
    outline(l3, "inner", dark(mid[1], 0.3))
    comp(img, l3)


def item_cabbage():
    img = new(32)
    draw_cabbage_head(img, 16, 17, 12.5, 11.5)
    return img


def berry_cluster(img, cx, cy, rx, ry, pal, r=2.3, spacing=3.4, hl=None, seed=0):
    rnd = random.Random(seed)
    pts = []
    row = 0
    y = cy - ry
    while y <= cy + ry:
        off = (spacing / 2) if row % 2 else 0
        x = cx - rx + off
        while x <= cx + rx:
            nx, ny = (x - cx) / rx, (y - cy) / ry
            if nx * nx + ny * ny <= 1.0:
                pts.append((x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3)))
            x += spacing
        y += spacing * 0.86
        row += 1
    layer = new(img.size[0], img.size[1])
    for (x, y) in sorted(pts, key=lambda p: p[1]):
        ellipse(layer, x, y, r, r, pal)
        if hl:
            put(layer, x - r * 0.5, y - r * 0.5, hl)
    outline(layer, "outer", dark(pal[3], 0.4))
    comp(img, layer)


def item_blackberry():
    img = new(32)
    pal = [C("#7A3D8E"), C("#4E2263"), C("#33163F"), C("#1E0C26")]
    berry_cluster(img, 16, 18.5, 8.2, 9.2, pal, r=2.4, spacing=3.6, hl=C("#B98BD0"), seed=11)
    lv = new(32)
    for ang in (-160, -115, -65, -20):
        leaf(lv, 16, 9, ang, 5, 1.8, LEAF, vein=False)
    line(lv, [(16, 9), (16, 5), (17.5, 2.5)], 2, STEM[1])
    outline(lv, "inner")
    comp(img, lv)
    return img


def item_tomato():
    img = new(32)
    body = new(32)
    ellipse(body, 16, 18.5, 12.5, 10.5, RED, wobble=lambda a: 1.0 - 0.035 * abs(math.sin(a * 2.5)))
    for dx in (-6, 6):
        line(body, curve_pts(16 + dx * 0.3, 10, 16 + dx, 17, dx * 0.15, 0, 5), 1,
             lambda t, s: alpha(RED[2], 255) if t < 0.8 else None)
    outline(body, "inner")
    for (x, y) in ((9, 13), (10, 13), (9, 14), (11, 12)):
        put(body, x, y, C("#FF9C8A"))
    put(body, 10, 12, C("#FFE3DA"))
    comp(img, body)
    cal = new(32)
    for ang in (180, 145, 105, 75, 35, 0, -150, -30):
        leaf(cal, 16, 10, ang, 6 if abs(ang) in (180, 0) else 5, 1.7, LEAF, vein=False)
    line(cal, [(16, 10.5), (16, 6.5), (17.5, 4)], 2, STEM[1])
    outline(cal, "inner")
    comp(img, cal)
    return img


def item_onion():
    img = new(32)
    body = new(32)
    pal = ramp(C("#C98A3A"))

    def hw(t):
        if t < 0.62:
            return 11.0 * math.sin(math.pi / 2 * (t / 0.62)) ** 1.15
        return 11.0 * math.sqrt(max(0.0, 1 - ((t - 0.62) / 0.40) ** 2))

    def tex(x, y, c, nx, t):
        k = nx * 3.0
        if abs(k - round(k)) < 0.14 and t > 0.1:
            return tone(c, -0.18)
        return c

    profile(body, 16, 5.5, 28.5, hw, pal, tex, ny_bias=0.62)
    outline(body, "inner")
    comp(img, body)
    neck = new(32)
    line(neck, [(16, 7), (16.5, 4), (18, 1.5)], 2, C("#8A5A2A"))
    outline(neck, "inner")
    comp(img, neck)
    roots = new(32)
    for (x, y) in ((13, 29), (14, 30), (15, 29), (16, 30), (17, 29), (18, 30), (19, 29), (16, 31)):
        put(roots, x, y, C("#D9C9A0"))
    comp(img, roots)
    put(img, 11, 13, C("#F2C77E"))
    put(img, 10, 14, C("#F2C77E"))
    return img


def item_corn():
    img = new(32)
    cob = new(32)
    ax0, ay0 = 7.5, 25.5
    d = (1 / math.sqrt(2), -1 / math.sqrt(2))
    n = (1 / math.sqrt(2), 1 / math.sqrt(2))
    kern = ramp(C("#F2C230"))

    def f(x, y):
        dx, dy = x - ax0, y - ay0
        u = dx * d[0] + dy * d[1]
        v = dx * n[0] + dy * n[1]
        if u < 3 or u > 25:
            return None
        hw = 5.4 * math.sqrt(max(0.0, 1 - ((u - 14) / 11.0) ** 6))
        if abs(v) > hw:
            return None
        ku = (u - 3) / 2.5
        kv = (v + 6) / 2.2
        side = v / (hw + 0.5)
        l = lambert(side * 0.7071, side * 0.7071)
        c = pick(kern, l, (0.7, 0.3, -0.25))
        if (ku - math.floor(ku)) < 0.25 or (kv - math.floor(kv)) < 0.22:
            c = tone(c, -0.25, 0.1, 0.05, 0.02)
        return c

    fill_fn(cob, f)
    outline(cob, "inner", C("#8A5A10"))
    comp(img, cob)
    husk = new(32)
    hp = ramp(C("#6FA83A"))
    leaf(husk, 6, 26, -82, 15, 3.4, hp, curve=-0.10, tip=1.0)
    leaf(husk, 6, 26, -8, 15, 3.4, hp, curve=0.10, tip=1.0)
    leaf(husk, 6, 26, -45, 9, 3.0, ramp(C("#9CC85A")), curve=0.0)
    line(husk, [(2, 30), (6, 26)], 2.6, C("#7C8A3A"))
    outline(husk, "inner")
    comp(img, husk)
    return img


# --------------------------------------------------------------------------
# seeds / bush items
# --------------------------------------------------------------------------
SEED_POS = [(8, 26), (12, 26.5), (16, 26), (20, 26.5), (24, 26),
            (10, 22.5), (14, 22.5), (18, 22.5), (22, 22.5),
            (12, 19), (16, 19), (20, 19), (14, 15.5), (18, 15.5)]


def seed_pile(base, rx, ry, outline_c, hl=None, seed=1, rot=True, cap=None):
    rnd = random.Random(seed)
    img = new(32)
    pal = ramp(base)
    order = sorted(SEED_POS, key=lambda p: p[1])
    for (x, y) in order:
        x += rnd.uniform(-0.6, 0.6)
        y += rnd.uniform(-0.5, 0.5)
        ang = rnd.uniform(-0.9, 0.9) if rot else 0
        ca, sa = math.cos(ang), math.sin(ang)
        s = new(32)

        def f(px, py, x=x, y=y, ca=ca, sa=sa):
            dx, dy = px - x, py - y
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            nx, ny = u / rx, v / ry
            if nx * nx + ny * ny <= 1:
                c = pick(pal, lambert(nx, ny), (0.7, 0.3, -0.2))
                if cap and v < -ry * 0.25:
                    c = cap
                return c
            return None

        fill_fn(s, f, (int(x - 5), int(y - 5), int(x + 6), int(y + 6)))
        if hl:
            put(s, x - rx * 0.4, y - ry * 0.4, hl)
        outline(s, "outer", outline_c)
        comp(img, s)
    return img


def item_rice_seeds():
    return seed_pile(C("#D8C08A"), 2.7, 1.4, C("#6E5A34"), C("#F4E6C0"), seed=3)


def item_cabbage_seeds():
    return seed_pile(C("#5A3A22"), 1.9, 1.8, C("#24160C"), C("#8E6A4A"), seed=4)


def item_tomato_seeds():
    return seed_pile(C("#EEE2A0"), 2.3, 1.7, C("#8A7A3A"), C("#FFFBE0"), seed=5)


def item_onion_seeds():
    return seed_pile(C("#2A2A32"), 2.1, 1.6, C("#08080A"), C("#7A7A8C"), seed=6)


def item_corn_seeds():
    return seed_pile(C("#F2C230"), 2.0, 2.3, C("#7A5208"), None, seed=7, rot=False, cap=C("#FBE7A0"))


def small_strawberry(img, cx, top, scale=1.0, ripe=True):
    body = new(img.size[0], img.size[1])
    pal = ramp(C("#D9232B")) if ripe else ramp(C("#9CCB5A"))
    h = 7.5 * scale
    profile(body, cx, top, top + h,
            lambda t: 3.3 * scale * math.sqrt(max(0.0, 1 - ((t - 0.28) / 0.78) ** 2)), pal)
    outline(body, "inner")
    if ripe:
        for (dx, dy) in ((-1, 2), (1, 3), (0, 5), (-1, 4)):
            if scale >= 1:
                put(body, cx + dx, top + dy, C("#F7DC6F"))
    comp(img, body)
    cal = new(img.size[0], img.size[1])
    for ang in (-170, -10, 160, 20):
        leaf(cal, cx, top + 0.8, ang, 3, 1.1, LEAF, vein=False)
    comp(img, cal)


def item_strawberry_bush():
    img = new(32)
    st = new(32)
    line(st, [(16, 31), (16, 22), (12, 14)], 2, C("#6B8A2E"))
    line(st, [(16, 22), (21, 15)], 2, C("#6B8A2E"))
    line(st, [(16, 25), (23, 21)], 1.5, C("#6B8A2E"))
    outline(st, "inner")
    comp(img, st)
    lv = new(32)
    for (x, y, base) in ((12, 14, -100), (21, 15, -80), (16, 20, -90), (9, 21, -150), (24, 18, -20)):
        for k in (-50, 0, 50):
            leaf(lv, x, y, base + k, 6.5, 2.6, LEAF)
    outline(lv, "inner")
    comp(img, lv)
    line(img, [(23, 21), (24, 23)], 1, C("#6B8A2E"))
    small_strawberry(img, 24.5, 23, 1.0)
    return img


def item_blackberry_bush():
    img = new(32)
    st = new(32)
    cane = C("#6B2E2A")
    line(st, [(16, 31), (15, 22), (11, 14)], 2, cane)
    line(st, [(15.5, 24), (21, 16)], 2, cane)
    line(st, [(16, 27), (23, 22)], 1.5, cane)
    for (x, y) in ((14, 20), (13, 17), (18, 20), (20, 24), (15, 27)):
        put(st, x - 1, y, C("#B07A6A"))
    outline(st, "inner")
    comp(img, st)
    lv = new(32)
    for (x, y, base) in ((11, 14, -105), (21, 16, -75), (8, 21, -160), (17, 19, -95)):
        for k in (-55, 0, 55):
            leaf(lv, x, y, base + k, 6.5, 2.6, LEAF_DARK)
    outline(lv, "inner")
    comp(img, lv)
    pal = [C("#7A3D8E"), C("#4E2263"), C("#33163F"), C("#1E0C26")]
    berry_cluster(img, 24, 25, 3.0, 3.2, pal, r=1.6, spacing=2.4, hl=C("#B98BD0"), seed=21)
    return img


# --------------------------------------------------------------------------
# knife / slices
# --------------------------------------------------------------------------
def item_knife():
    img = new(32)
    ax0, ay0 = 4.5, 27.5
    d = (1 / math.sqrt(2), -1 / math.sqrt(2))
    n = (1 / math.sqrt(2), 1 / math.sqrt(2))

    def uv(x, y):
        dx, dy = x - ax0, y - ay0
        return dx * d[0] + dy * d[1], dx * n[0] + dy * n[1]

    blade = new(32)

    def fb(x, y):
        u, v = uv(x, y)
        if u < 12 or u > 33:
            return None
        t = (u - 12) / 21.0
        top = -1.4 + 1.4 * max(0.0, (t - 0.75) / 0.25) ** 1.2
        bot = 3.6 * math.sqrt(max(0.0, 1 - t ** 2.2))
        if v < top - 0.5 or v > bot + 0.3:
            return None
        if v > bot - 0.9:
            return C("#FFFFFF")
        if v < top + 0.6:
            return C("#8E949C")
        rel = (v - top) / max(0.5, bot - top)
        c = IRON[1] if rel > 0.45 else IRON[0]
        if int(x + y) % 5 == 0 and rel < 0.7:
            c = tone(c, -0.06)
        return c

    fill_fn(blade, fb)
    outline(blade, "outer", C("#2E3238"))
    comp(img, blade)

    guard = new(32)

    def fg(x, y):
        u, v = uv(x, y)
        if 10.3 <= u <= 12.3 and -2.6 <= v <= 4.6:
            return pick(ramp(C("#6E737A")), lambert(-0.3 if u < 11.3 else 0.3, v / 5))
        return None

    fill_fn(guard, fg)
    outline(guard, "outer", C("#22252A"))
    comp(img, guard)

    handle = new(32)
    hp = ramp(C("#8B5A2B"))

    def fh(x, y):
        u, v = uv(x, y)
        if 0 <= u <= 10.4 and abs(v - 0.8) <= 1.9:
            c = pick(hp, lambert(0, (v - 0.8) / 2.2), (0.6, 0.2, -0.3))
            if abs(u - 3.5) < 0.6 or abs(u - 7.5) < 0.6:
                c = C("#D8D8D8") if abs(v - 0.8) < 0.9 else c
            return c
        return None

    fill_fn(handle, fh)
    outline(handle, "outer", C("#3A2210"))
    comp(img, handle)
    return img


def item_tomato_slices():
    img = new(32)
    for (cx, cy) in ((10.5, 11.5), (21.5, 13.5), (14.5, 22.5)):
        s = new(32)
        r = 7.0

        def f(x, y, cx=cx, cy=cy):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r:
                return None
            if d > r - 1.2:
                return C("#B01A16")
            ang = math.atan2(dy, dx)
            seg = (ang / (2 * math.pi) * 4) % 1.0
            if d < 1.8:
                return C("#F08A70")
            if 2.6 < d < 5.0 and 0.18 < seg < 0.82:
                if abs(d - 3.8) < 0.6 and abs(seg - 0.5) < 0.2:
                    return C("#F7E08A")
                return C("#F26A52")
            return C("#E23B2E") if (dx + dy) > -3 else C("#EC5A44")

        fill_fn(s, f)
        outline(s, "outer", C("#5E0A08"))
        comp(img, s)
    return img


def item_cabbage_slices():
    img = new(32)
    rnd = random.Random(42)
    cols = [C("#A8D67C"), C("#86C25A"), C("#C8E8A0"), C("#6FAE45")]
    for i in range(24):
        s = new(32)
        x0 = rnd.uniform(5, 23)
        y0 = rnd.uniform(8, 25)
        ang = rnd.uniform(0, math.pi)
        L = rnd.uniform(8, 13)
        bend = rnd.uniform(-3, 3)
        x1 = max(3, min(29, x0 + math.cos(ang) * L))
        y1 = max(4, min(29, y0 + math.sin(ang) * L * 0.6))
        c = cols[i % 4]
        line(s, curve_pts(x0, y0, x1, y1, bend, -abs(bend) * 0.5, 8), 2.0,
             lambda t, sd, c=c: c if sd < 0 else tone(c, -0.15))
        outline(s, "outer", C("#2F5E1C"))
        comp(img, s)
    return img


def item_onion_slices():
    img = new(32)
    rings = [(11, 12, 7.0), (21, 14, 6.5), (14, 22, 7.0), (22, 24, 4.5)]
    for (cx, cy, r) in rings:
        s = new(32)

        def f(x, y, cx=cx, cy=cy, r=r):
            d = math.hypot(x - cx, y - cy)
            if r - 2.3 <= d <= r:
                if d > r - 0.8:
                    return C("#9E5C9E")
                return C("#F4EEF4") if (x - cx + y - cy) < 0 else C("#DCCFE0")
            if r - 4.6 <= d <= r - 3.3 and r > 5:
                return C("#E8DDEA")
            return None

        fill_fn(s, f)
        outline(s, "outer", C("#4E2A50"))
        comp(img, s)
    return img


# --------------------------------------------------------------------------
# bowls / dishes
# --------------------------------------------------------------------------
RIM_Y = 14.5
RIM_RX, RIM_RY = 13.5, 4.5
IN_RX, IN_RY = 11.3, 3.2
DEPTH = 12.5


def bowl_back():
    b = new(32)

    def f(x, y):
        nx, ny = (x - 16) / RIM_RX, (y - RIM_Y) / RIM_RY
        if nx * nx + ny * ny <= 1:
            ix, iy = (x - 16) / IN_RX, (y - RIM_Y) / IN_RY
            if ix * ix + iy * iy <= 1:
                return C("#4E3015")
            return WOOD[0] if y < RIM_Y else WOOD[1]
        return None

    fill_fn(b, f)
    return b


def bowl_front():
    b = new(32)

    def f(x, y):
        if y < RIM_Y:
            return None
        nx, ny = (x - 16) / RIM_RX, (y - RIM_Y) / DEPTH
        if nx * nx + ny * ny > 1:
            return None
        ix, iy = (x - 16) / IN_RX, (y - RIM_Y) / IN_RY
        if ix * ix + iy * iy <= 1:
            return None
        rx_, ry_ = (x - 16) / RIM_RX, (y - RIM_Y) / RIM_RY
        if rx_ * rx_ + ry_ * ry_ <= 1:
            return WOOD[0]
        c = pick(WOOD, lambert(nx * 0.95, ny * 0.7), (0.62, 0.3, -0.1))
        ixx, iyy = int(x), int(y)
        if iyy % 3 == 0 and (ixx * 7 + iyy * 3) % 5 < 2:
            c = tone(c, -0.12)
        return c

    fill_fn(b, f)
    rect(b, 12, 27, 9, 1, WOOD[2])
    outline(b, "outer", C("#3A2210"))
    return b


def dish(contents_fn, mound=False):
    img = new(32)
    back = bowl_back()
    outline(back, "outer", C("#3A2210"))
    comp(img, back)
    cont = new(32)
    contents_fn(cont)
    comp(img, cont)
    comp(img, bowl_front())
    return img


def soup_surface(color, bits=(), seed=0, bubbles=True):
    def fn(img):
        rnd = random.Random(seed)
        pal = ramp(color)

        def f(x, y):
            nx, ny = (x - 16) / IN_RX, (y - RIM_Y - 0.3) / IN_RY
            if nx * nx + ny * ny <= 1:
                if -0.75 < nx < -0.1 and -0.6 < ny < -0.1 and abs(ny + 0.35 + nx * 0.2) < 0.18:
                    return pal[0]
                return pal[1] if ny < 0.45 else pal[2]
            return None

        fill_fn(img, f)
        if bubbles:
            for (x, y) in ((19, 13), (12, 16), (22, 15)):
                put(img, x, y, pal[0])
                put(img, x + 1, y + 1, pal[2])
        for c in bits:
            for _ in range(3):
                x = rnd.randint(8, 23)
                y = rnd.randint(13, 16)
                nx, ny = (x - 16) / (IN_RX - 1), (y - RIM_Y) / (IN_RY - 0.6)
                if nx * nx + ny * ny <= 1:
                    put(img, x, y, c)
                    put(img, x + 1, y, tone(c, -0.25))
    return fn


def salad(leaf_pal_list, bits, seed):
    def fn(img):
        rnd = random.Random(seed)
        lv = new(32)
        spots = [(9, 13, -130), (23, 13, -50), (16, 9, -95), (12, 10, -120), (20, 9, -70),
                 (16, 13, -90), (7, 14, -160), (25, 14, -20), (14, 6, -100)]
        for i, (x, y, a) in enumerate(spots):
            leaf(lv, x, y + 2, a + rnd.uniform(-15, 15), 8, 3.4, leaf_pal_list[i % len(leaf_pal_list)])
        outline(lv, "inner")
        comp(img, lv)
        bl = new(32)
        for (x, y, kind) in bits:
            if kind == "tomato":
                ellipse(bl, x, y, 2.2, 2.0, ramp(C("#D8322A")))
                put(bl, x, y, C("#F7DC6F"))
            elif kind == "onion":
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        d = math.hypot(dx, dy)
                        if 1.2 < d <= 2.3:
                            put(bl, x + dx, y + dy, C("#B06AB0") if dy > 0 else C("#E8D8EA"))
            elif kind == "corn":
                put(bl, x, y, C("#F7D24A"))
                put(bl, x + 1, y, C("#E0A820"))
                put(bl, x, y + 1, C("#E0A820"))
            elif kind == "strawberry":
                ellipse(bl, x, y, 2.4, 2.2, ramp(C("#D9232B")))
                put(bl, x - 1, y, C("#F7DC6F"))
                put(bl, x + 1, y + 1, C("#F7DC6F"))
            elif kind == "blackberry":
                pal = [C("#7A3D8E"), C("#4E2263"), C("#33163F"), C("#1E0C26")]
                for (dx, dy) in ((0, 0), (1.6, 0.3), (0.8, 1.5), (-0.8, 1.2)):
                    ellipse(bl, x + dx, y + dy, 1.3, 1.3, pal)
        outline(bl, "outer", C("#2A1A10", 255))
        comp(img, bl)
    return fn


def item_vegetable_salad():
    return dish(salad([LEAF_LIGHT, LEAF, ramp(C("#A6D47A"))],
                      [(11, 9, "tomato"), (20, 12, "tomato"), (16, 6, "onion"), (22, 7, "corn"),
                       (9, 13, "corn"), (14, 12, "onion"), (17, 10, "corn")], 31))


def item_berry_salad():
    return dish(salad([ramp(C("#8CC850")), LEAF_LIGHT],
                      [(11, 10, "strawberry"), (20, 8, "blackberry"), (16, 12, "strawberry"),
                       (13, 5, "blackberry"), (21, 13, "strawberry"), (8, 13, "blackberry")], 32))


def item_vegetable_soup():
    return dish(soup_surface(C("#C47A2C"), (C("#5FA83A"), C("#F2C230"), C("#D8322A")), seed=33))


def item_tomato_soup():
    return dish(soup_surface(C("#C8301F"), (C("#F06A50"), C("#5FA83A")), seed=34))


def item_onion_soup():
    def fn(img):
        soup_surface(C("#C99A58"), (), seed=35)(img)
        for (cx, cy) in ((12, 14.5), (19, 15)):
            for dx in range(-3, 4):
                for dy in range(-2, 3):
                    d = math.hypot(dx, dy * 1.4)
                    if 1.6 < d <= 2.8:
                        put(img, cx + dx, cy + dy, C("#F2E6D4") if dy <= 0 else C("#B78AB0"))
    return dish(fn)


def item_corn_soup():
    return dish(soup_surface(C("#EAC24A"), (C("#FFE07A"), C("#5FA83A")), seed=36))


def item_rice_bowl():
    def fn(img):
        cream = ramp(C("#F2F0E8"))

        def f(x, y):
            nx, ny = (x - 16) / 11.8, (y - RIM_Y - 0.5) / 8.0
            if nx * nx + ny * ny <= 1 and y <= RIM_Y + 3:
                c = pick(cream, lambert(nx, min(0, ny)), (0.75, 0.3, -0.2))
                ix, iy = int(x), int(y)
                if (ix + 2 * (iy % 2)) % 3 == 0 and (iy % 2 == 0):
                    c = C("#D6D2C4")
                elif (ix * 5 + iy) % 7 == 0:
                    c = C("#FFFFFF")
                return c
            return None

        fill_fn(img, f)
        outline(img, "inner", C("#B9B3A0"))
        lv = new(32)
        leaf(lv, 18, 8, -40, 5, 1.8, LEAF_LIGHT, vein=False)
        leaf(lv, 18, 8, -120, 4, 1.6, LEAF, vein=False)
        outline(lv, "inner")
        comp(img, lv)
    return dish(fn)


def item_cooking_pot():
    img = new(32)
    steam = new(32)
    for (x0, ph) in ((12, 0), (19, 2)):
        for y in range(1, 9):
            x = x0 + round(math.sin((y + ph) * 0.9) * 1.2)
            put(steam, x, y, (235, 235, 240, 150 if y > 3 else 90))
    comp(img, steam)
    body = new(32)

    def fb(x, y):
        if 12.5 <= y <= 28.5 and 4.5 <= x <= 27.5:
            # rounded bottom corners
            if y > 25.5:
                dx = max(0, abs(x - 16) - 7.5)
                dy = y - 25.5
                if dx * dx + dy * dy > 9.5:
                    return None
            nx = (x - 16) / 12.5
            c = pick(POT, lambert(nx * 0.95, (y - 22) / 18), (0.55, 0.2, -0.2))
            ix, iy = int(x), int(y)
            if (ix * 3 + iy * 7) % 11 == 0:
                c = tone(c, 0.08)
            if iy == 16 and ix % 5 == 2:
                c = C("#AEB6C0")
            if iy == 17 and ix % 5 == 2:
                c = POT[3]
            return c
        return None

    fill_fn(body, fb)
    outline(body, "inner", C("#1B1E22"))
    comp(img, body)
    rim = new(32)

    def fr(x, y):
        nx, ny = (x - 16) / 13.5, (y - 11.5) / 3.6
        if nx * nx + ny * ny <= 1:
            ix, iy = (x - 16) / 11.2, (y - 11.6) / 2.3
            if ix * ix + iy * iy <= 1:
                return C("#E08A2E") if iy < 0.3 else C("#C46A1E")
            return C("#8C949E") if y < 11.5 else C("#6A727C")
        return None

    fill_fn(rim, fr)
    put(rim, 13, 11, C("#F6B860"))
    put(rim, 18, 12, C("#F6B860"))
    put(rim, 15, 10, C("#F6B860"))
    outline(rim, "outer", C("#1B1E22"))
    comp(img, rim)
    hd = new(32)
    for x0 in (1, 28):
        rect(hd, x0, 14, 3, 4, C("#5C646E"))
        put(hd, x0 + (1 if x0 == 1 else 1), 15, C("#22262B"))
        put(hd, x0 + 1, 16, C("#22262B"))
    outline(hd, "outer", C("#1B1E22"))
    comp(img, hd)
    return img


# --------------------------------------------------------------------------
# crops (32x32, transparent, grow from the bottom row)
# --------------------------------------------------------------------------
def blade(img, x0, h, lean, bend, pal, width=2.0):
    pts = [(x0 + lean * t + bend * t * t, 32 - h * t) for t in [i / 8 for i in range(9)]]

    def col(t, s):
        if t > 0.92 and width > 1:
            return pal[1]
        return pal[0] if s < 0 else (pal[1] if t > 0.3 else pal[2])

    line(img, pts[:5], width, col)
    line(img, pts[4:], max(1.0, width - 1), lambda t, s: pal[1] if s < 0 else pal[2])
    return pts[-1]


def crop_rice(s):
    img = new(32)
    rnd = random.Random(100 + s)
    heights = [7, 14, 21, 26][s]
    n = [5, 7, 9, 9][s]
    pal = [LEAF_LIGHT, LEAF_LIGHT, ramp(C("#6FA838")), ramp(C("#A8B048"))][s]
    pal2 = [LEAF, LEAF, LEAF, ramp(C("#8FA040"))][s]
    layer = new(32)
    tops = []
    for i in range(n):
        x0 = 3 + i * (26.0 / max(1, n - 1)) + rnd.uniform(-0.8, 0.8)
        h = heights * rnd.uniform(0.75, 1.0)
        lean = (x0 - 16) * 0.25 + rnd.uniform(-1.5, 1.5)
        top = blade(layer, x0, h, lean, rnd.uniform(-2, 2), pal if i % 2 else pal2, 2.0)
        tops.append(top)
    outline(layer, "inner", k=0.4)
    comp(img, layer)
    if s >= 2:
        grain = ramp(C("#E2BC4E")) if s == 3 else ramp(C("#B8C860"))
        pan = new(32)
        for i, (tx, ty) in enumerate(tops):
            if i % 2 == 1 or s == 3:
                dirn = 1 if tx < 16 else -1
                if i % 3 == 0:
                    dirn = -dirn
                pts = []
                for k in range(8):
                    t = k / 7.0
                    pts.append((tx + dirn * 6 * t, ty - 2.5 * math.sin(math.pi * t * 0.7) + 5.5 * t * t))
                line(pan, pts, 1, C("#9A8A3A") if s == 3 else STEM[1])
                for k in range(2, 8):
                    px_, py_ = pts[k]
                    put(pan, px_ + dirn * 0.5, py_ + 1, grain[1])
                    put(pan, px_, py_ - 0.6 + 2, grain[2])
                    if k % 2 == 0:
                        put(pan, px_ - dirn, py_ + 1, grain[0])
        comp(img, pan)
    return img


def crop_cabbage(s):
    img = new(32)
    lv = new(32)
    if s == 0:
        line(lv, [(16, 32), (16, 27)], 1.5, STEM[1])
        leaf(lv, 16, 27.5, -150, 5, 2.5, LEAF_LIGHT)
        leaf(lv, 16, 27.5, -30, 5, 2.5, LEAF_LIGHT)
        put(lv, 13, 31, LEAF[2])
        line(lv, [(9, 32), (9, 29)], 1, STEM[1])
        leaf(lv, 9, 29.5, -140, 3, 1.5, LEAF_LIGHT, vein=False)
        leaf(lv, 9, 29.5, -40, 3, 1.5, LEAF_LIGHT, vein=False)
        line(lv, [(23, 32), (23, 29)], 1, STEM[1])
        leaf(lv, 23, 29.5, -140, 3, 1.5, LEAF_LIGHT, vein=False)
        leaf(lv, 23, 29.5, -40, 3, 1.5, LEAF_LIGHT, vein=False)
        outline(lv, "inner", k=0.45)
        comp(img, lv)
        return img
    sizes = {1: (10, 3.4), 2: (11, 5.0), 3: (13, 6.0)}[s]
    angs = {1: (-140, -108, -72, -40), 2: (-170, -140, -110, -70, -40, -10),
            3: (-178, -150, -30, -2)}[s]
    pal = ramp(C("#4F8F35")) if s == 3 else LEAF
    for a in angs:
        leaf(lv, 16, 30.5, a, sizes[0], sizes[1], pal, curve=0.0 if s == 1 else 0.06)
    outline(lv, "inner")
    comp(img, lv)
    if s == 2:
        draw_cabbage_head(img, 16, 26, 6, 5.2, outer=False)
    if s == 3:
        draw_cabbage_head(img, 16, 21.8, 10.5, 9.0, outer=True)
    return img


def crop_tomato(s):
    img = new(32)
    H = [7, 15, 23, 29][s]
    if s >= 1:
        stake = new(32)
        rect(stake, 15, 32 - H - 1, 2, H + 1, C("#9A6E3E"))
        rect(stake, 15, 32 - H - 1, 1, H + 1, C("#B88A52"))
        outline(stake, "inner", C("#5A3A1C"))
        comp(img, stake)
    st = new(32)
    pts = [(16 + 2.0 * math.sin(t * 5.0) * (1 if s else 0.3), 32 - H * t) for t in [i / 12 for i in range(13)]]
    line(st, pts, 2 if s else 1.5, STEM[1])
    outline(st, "inner", k=0.4)
    comp(img, st)
    lv = new(32)
    nodes = [0.3, 0.55, 0.8, 1.0][: [2, 3, 4, 4][s]]
    if s == 0:
        nodes = [0.95]
    for i, t in enumerate(nodes):
        x = 16 + 2.0 * math.sin(t * 5.0) * (1 if s else 0.3)
        y = 32 - H * t
        L = [4.5, 6.5, 8, 8.5][s]
        if t >= 0.95 or s == 0:
            leaf(lv, x, y, -150, L * 0.8, L * 0.35, LEAF)
            leaf(lv, x, y, -30, L * 0.8, L * 0.35, LEAF)
        else:
            a = -165 if i % 2 == 0 else -15
            leaf(lv, x, y, a, L, L * 0.38, LEAF, curve=0.08)
            leaf(lv, x, y, a + (35 if i % 2 == 0 else -35), L * 0.6, L * 0.28, LEAF_LIGHT)
            leaf(lv, x, y, (-15 if i % 2 == 0 else -165), L * 0.7, L * 0.3, LEAF_LIGHT, curve=0.08)
    outline(lv, "inner")
    comp(img, lv)
    if s >= 2:
        fr = new(32)
        pal = RED if s == 3 else ramp(C("#8CC44A"))
        r = 3.3 if s == 3 else 2.4
        spots = [(9, 21), (23, 17), (10, 12), (22, 26), (12, 27)] if s == 3 else [(10, 20), (22, 16), (21, 26)]
        for (x, y) in spots:
            line(fr, [(16, y - 4), (x, y - r)], 1, STEM[2])
            sphere(fr, x, y, r, pal, C("#FFB0A0") if s == 3 else C("#D8F0A8"))
            put(fr, x, y - r, LEAF[1])
        outline(fr, "inner", k=0.45)
        comp(img, fr)
        if s == 2:
            for (x, y) in ((20, 9), (11, 14)):
                for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                    put(img, x + dx, y + dy, C("#F7D83A"))
                put(img, x, y, C("#C88A10"))
    return img


def crop_onion(s):
    img = new(32)
    H = [7, 13, 19, 23][s]
    plants = [9, 22] if s else [10, 21]
    if s == 3:
        bl = new(32)
        for i, x in enumerate(plants):
            base = C("#EEE4EE") if i == 0 else C("#B66AA8")
            ellipse(bl, x, 28.3, 4.6, 3.9, ramp(base))
            for dx in (-2, 0, 2):
                put(bl, x + dx, 27 + abs(dx) // 2, tone(base, -0.18))
        outline(bl, "inner")
        comp(img, bl)
    lv = new(32)
    for x in plants:
        for k, (dx, bend) in enumerate(((-5, -1.5), (-2, -0.5), (1.5, 0.5), (4.5, 1.5))):
            h = H * (0.8 + 0.2 * (k % 2))
            y0 = 26 if s == 3 else 32
            pts = curve_pts(x + dx * 0.2, y0, x + dx, y0 - h, bend, 0, 8)
            tipc = C("#B8B048") if s == 3 else None

            def col(t, sd, tipc=tipc):
                if tipc and t > 0.85:
                    return tipc
                return LEAF_LIGHT[0] if sd < 0 else LEAF_LIGHT[2]

            line(lv, pts, 2.0, col)
    outline(lv, "inner", k=0.4)
    comp(img, lv)
    return img


def crop_corn(s):
    img = new(32)
    H = [10, 18, 26, 31][s]
    stalk = new(32)
    w = [2, 2.5, 3, 3][s]
    line(stalk, [(16, 32), (16, 32 - H)], w, lambda t, sd: STEM[0] if sd > 0 else STEM[2])
    for t in (0.3, 0.55, 0.8):
        y = 32 - H * t
        put(stalk, 15, y, STEM[3])
        put(stalk, 16, y, STEM[3])
    outline(stalk, "inner", k=0.45)
    comp(img, stalk)
    lv = new(32)
    spots = {0: [(0.5, -150), (0.7, -30)],
             1: [(0.35, -160), (0.55, -20), (0.8, -150)],
             2: [(0.25, -165), (0.42, -15), (0.6, -155), (0.78, -25)],
             3: [(0.15, -165), (0.3, -15), (0.48, -160), (0.66, -20), (0.82, -150)]}[s]
    for t, a in spots:
        y = 32 - H * t
        L = [7, 10, 13, 13][s]
        leaf(lv, 16, y, a, L, 2.4, LEAF if a < -90 else LEAF_LIGHT, curve=0.10 if a < -90 else -0.10,
             power=0.55)
    leaf(lv, 16, 33 - H, -90, 4, 1.5, LEAF_LIGHT, vein=False)
    outline(lv, "inner")
    comp(img, lv)
    if s >= 2:
        ts = new(32)
        tc = C("#D8B860") if s == 3 else C("#A8B860")
        for dx in (-3, -1.5, 0, 1.5, 3):
            line(ts, [(16, 33 - H), (16 + dx, 33 - H - 4 + abs(dx) * 0.7)], 1, tc)
        comp(img, ts)
    if s == 3:
        for (cy, dirn) in ((17, 1), (21, -1)):
            cb = new(32)
            a = math.radians(-90 + dirn * 32)
            ca, sa = math.cos(a), math.sin(a)
            x0, y0 = 16 + dirn * 1.5, cy + 3

            def f(x, y, x0=x0, y0=y0, ca=ca, sa=sa):
                dx, dy = x - x0, y - y0
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if 0 <= u <= 9 and abs(v) <= 2.4 * math.sqrt(max(0, 1 - ((u - 4.5) / 4.8) ** 4)):
                    if u < 4 or abs(v) > 1.4:
                        return LEAF_LIGHT[1] if v < 0 else LEAF_LIGHT[2]
                    return C("#F7D24A") if (int(u * 1.3) + int(v + 3)) % 2 else C("#E0A820")
                return None

            fill_fn(cb, f)
            outline(cb, "inner", k=0.5)
            tx, ty = x0 + ca * 9.5, y0 + sa * 9.5
            put(cb, tx, ty, C("#8A5A2A"))
            put(cb, tx + dirn, ty - 1, C("#B8823A"))
            comp(img, cb)
    return img


def strawberry_leaf_group(img, x, y, base, L, pal):
    for k in (-55, 0, 55):
        leaf(img, x, y, base + k, L, L * 0.42, pal)


def crop_strawberry(s):
    img = new(32)
    st = new(32)
    lv = new(32)
    stems = {0: [(14, 25), (19, 26)],
             1: [(11, 21), (16, 19), (21, 22)],
             2: [(8, 21), (13, 16), (19, 15), (24, 20), (16, 24)],
             3: [(7, 21), (12, 15), (19, 14), (25, 19), (16, 23)]}[s]
    L = [4, 5, 6, 6.5][s]
    for (x, y) in stems:
        line(st, curve_pts(16, 32, x, y, 0, 0, 4), 1.2, STEM[1])
        a = math.degrees(math.atan2(y - 32, x - 16))
        strawberry_leaf_group(lv, x, y, a, L, LEAF)
    comp(img, st)
    outline(lv, "inner")
    comp(img, lv)
    if s == 2:
        for (x, y) in ((10, 26), (22, 25), (17, 12)):
            for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, 1)):
                put(img, x + dx, y + dy, C("#FFFFFF") if (dx + dy) % 2 else C("#E8E8E0"))
            put(img, x, y, C("#F2C030"))
    if s == 3:
        for (x, y) in ((9, 24), (22, 23), (15, 26), (25, 27)):
            line(img, [(x, y - 3), (x, y)], 1, STEM[2])
            small_strawberry(img, x + 0.5, y, 0.95)
    return img


def crop_blackberry(s):
    img = new(32)
    H = [9, 15, 21, 27][s]
    cane = ramp(C("#7A3A2E"))
    st = new(32)
    canes = [(-9, 0.9), (8, 0.95), (-3, 1.0), (4, 0.85)][: [2, 3, 4, 4][s]]
    tips = []
    for (dx, hk) in canes:
        h = H * hk
        pts = [(16 + dx * t + dx * 0.4 * t * t, 32 - h * math.sin(t * math.pi * 0.62) / math.sin(math.pi * 0.62))
               for t in [i / 10 for i in range(11)]]
        line(st, pts, 1.6, lambda t, sd: cane[0] if sd < 0 else cane[2])
        for k in (3, 6, 8):
            put(st, pts[k][0] + 1, pts[k][1], C("#C89A8A"))
        tips.append(pts)
    outline(st, "inner", k=0.4)
    comp(img, st)
    lv = new(32)
    L = [4, 5.5, 6.5, 7][s]
    for pts in tips:
        for k in (4, 7, 10):
            x, y = pts[k]
            strawberry_leaf_group(lv, x, y, -90 + (x - 16) * 4, L, LEAF_DARK)
    outline(lv, "inner")
    comp(img, lv)
    if s == 2:
        for (x, y) in ((8, 16), (24, 14), (16, 9)):
            for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                put(img, x + dx, y + dy, C("#F6E6EE"))
            put(img, x, y, C("#E8C040"))
        for (x, y) in ((11, 23), (21, 21)):
            berry_cluster(img, x, y, 2.2, 2.2, ramp(C("#C8302A")), r=1.3, spacing=2.0, seed=x)
    if s == 3:
        pal = [C("#7A3D8E"), C("#4E2263"), C("#33163F"), C("#1E0C26")]
        for i, (x, y) in enumerate(((8, 18), (24, 16), (13, 25), (21, 24), (16, 11))):
            berry_cluster(img, x, y, 2.6, 3.0, pal, r=1.5, spacing=2.2, hl=C("#B98BD0"), seed=50 + i)
    return img


# --------------------------------------------------------------------------
# cutting board
# --------------------------------------------------------------------------
def oak_grain(img, x0, y0, w, h, horizontal=True, seed=0):
    rnd = random.Random(seed)
    px = img.load()
    plank_h = 8
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            a = (y - y0) if horizontal else (x - x0)
            b = (x - x0) if horizontal else (y - y0)
            pl = a // plank_h
            c = OAK[1]
            g = math.sin(b * 0.35 + pl * 2.1 + math.sin(a * 0.9 + pl) * 1.5)
            if g > 0.75:
                c = OAK[2]
            elif g < -0.85:
                c = OAK[0]
            if a % plank_h == plank_h - 1:
                c = OAK[3]
            if a % plank_h == 0:
                c = tone(OAK[0], 0.03)
            if rnd.random() < 0.04:
                c = tone(c, -0.06)
            px[x, y] = c


def block_cutting_board_top():
    img = new(32)
    oak_grain(img, 0, 0, 32, 32, horizontal=True, seed=7)
    for (x, y, L) in ((8, 6, 6), (17, 19, 7), (12, 25, 5), (21, 9, 5)):
        for i in range(L):
            put(img, x + i, y + i // 3, C("#A07E48"))
    ImageDraw.Draw(img).rectangle([0, 0, 31, 31], outline=OAK[3])
    ImageDraw.Draw(img).line([(1, 1), (30, 1)], fill=OAK[0])
    ImageDraw.Draw(img).line([(1, 1), (1, 30)], fill=OAK[0])
    return img


def block_cutting_board_side():
    img = new(32)
    oak_grain(img, 0, 0, 32, 32, horizontal=True, seed=8)
    px = img.load()
    for y in range(32):
        for x in range(32):
            if y % 4 == 0:
                px[x, y] = OAK[0]
            elif y % 4 == 3:
                px[x, y] = OAK[3]
    for x in range(0, 32, 16):
        for y in range(32):
            px[x, y] = OAK[2]
    return img


# --------------------------------------------------------------------------
# cooking pot block textures (64x64)
# --------------------------------------------------------------------------
def metal_fill(img, base_pal, seed, vertical=True, box=None):
    rnd = random.Random(seed)
    w, h = img.size
    x0, y0, x1, y1 = box if box else (0, 0, w, h)
    px = img.load()
    streak = [rnd.uniform(-1, 1) for _ in range(max(w, h))]
    for y in range(y0, y1):
        for x in range(x0, x1):
            s = streak[x] if vertical else streak[y]
            c = base_pal[1]
            if s > 0.6:
                c = base_pal[0]
            elif s < -0.55:
                c = base_pal[2]
            if rnd.random() < 0.06:
                c = tone(c, rnd.choice((-0.07, 0.07)))
            px[x, y] = c


def rivet(img, x, y):
    put(img, x, y, C("#B8C0CA"))
    put(img, x + 1, y, C("#8C949E"))
    put(img, x, y + 1, C("#8C949E"))
    put(img, x + 1, y + 1, C("#2A2E34"))
    put(img, x + 2, y + 1, C("#1E2126"))
    put(img, x + 1, y + 2, C("#1E2126"))


def block_pot_side():
    img = new(64)
    metal_fill(img, POT, 1)
    px = img.load()
    for y in range(64):
        for x in range(64):
            c = px[x, y]
            if y > 48:
                c = mix(c, C("#23262B"), (y - 48) / 30.0)
            px[x, y] = c
    rect(img, 0, 0, 64, 6, C("#7A828C"))
    rect(img, 0, 0, 64, 1, C("#A4ACB6"))
    rect(img, 0, 5, 64, 1, C("#2A2E34"))
    for yb in (10, 52):
        rect(img, 0, yb, 64, 4, C("#5C646E"))
        rect(img, 0, yb, 64, 1, C("#7A828C"))
        rect(img, 0, yb + 3, 64, 1, C("#2E3238"))
        for x in range(3, 64, 8):
            rivet(img, x, yb + 1)
    rect(img, 0, 63, 64, 1, C("#16181C"))
    for (x, y) in ((6, 20), (7, 21), (7, 22), (8, 23)):
        put(img, x, y, C("#8E96A0"))
    return img


def block_pot_bottom():
    img = new(64)
    metal_fill(img, ramp(C("#3A4048")), 2)
    px = img.load()
    for y in range(64):
        for x in range(64):
            d = math.hypot(x - 31.5, y - 31.5)
            if abs(d - 22) < 0.8 or abs(d - 12) < 0.8:
                px[x, y] = C("#2A2E34")
            elif abs(d - 23) < 0.6 or abs(d - 13) < 0.6:
                px[x, y] = C("#5C646E")
    ImageDraw.Draw(img).rectangle([0, 0, 63, 63], outline=C("#1E2126"))
    return img


def block_pot_top_rim():
    img = new(64)
    metal_fill(img, ramp(C("#7A828C")), 3, vertical=False)
    rect(img, 0, 0, 64, 2, C("#B8C0CA"))
    rect(img, 0, 62, 64, 2, C("#3A4048"))
    rect(img, 0, 0, 2, 64, C("#A4ACB6"))
    rect(img, 62, 0, 2, 64, C("#3A4048"))
    return img


def block_pot_inner():
    img = new(64)
    metal_fill(img, ramp(C("#2E3339")), 4)
    px = img.load()
    for y in range(64):
        for x in range(64):
            if y < 6:
                px[x, y] = mix(px[x, y], C("#5C646E"), (6 - y) / 8)
            if y > 40:
                px[x, y] = mix(px[x, y], C("#5A3A20"), (y - 40) / 80)
    return img


def block_pot_soup():
    img = new(64)
    rnd = random.Random(9)
    pal = ramp(C("#D9822B"))
    px = img.load()
    for y in range(64):
        for x in range(64):
            g = math.sin(x * 0.21 + math.sin(y * 0.17) * 2.0) + math.sin(y * 0.13 + x * 0.05)
            c = pal[1]
            if g > 1.55:
                c = pal[0]
            elif g < -1.5:
                c = pal[2]
            if rnd.random() < 0.05:
                c = tone(c, rnd.choice((-0.06, 0.06)))
            px[x, y] = c
    for _ in range(14):
        x, y = rnd.randint(3, 58), rnd.randint(3, 58)
        r = rnd.choice((1.5, 2.2, 3.0))
        for yy in range(int(y - r - 1), int(y + r + 2)):
            for xx in range(int(x - r - 1), int(x + r + 2)):
                d = math.hypot(xx - x, yy - y)
                if r - 0.7 <= d <= r + 0.3:
                    put(img, xx, yy, C("#F7C070") if (xx - x + yy - y) < 0 else pal[2])
        put(img, x - r * 0.4, y - r * 0.4, C("#FFE2B0"))
    bits = (C("#5FA83A"), C("#F2C230"), C("#C8301F"), C("#F2EEE0"))
    for i in range(18):
        x, y = rnd.randint(2, 59), rnd.randint(2, 59)
        c = bits[i % 4]
        rect(img, x, y, 3, 2, c)
        rect(img, x, y + 2, 3, 1, tone(c, -0.3))
        put(img, x, y, tone(c, 0.2))
    return img


def block_pot_handle():
    img = new(64)
    metal_fill(img, ramp(C("#5C646E")), 5, vertical=False)
    rect(img, 0, 0, 64, 3, C("#9AA2AC"))
    rect(img, 0, 3, 64, 2, C("#7A828C"))
    rect(img, 0, 59, 64, 2, C("#3A4048"))
    rect(img, 0, 61, 64, 3, C("#22262B"))
    for x in (4, 56):
        rivet(img, x, 28)
    return img


def block_pot_lid():
    img = new(64)
    metal_fill(img, POT, 6)
    px = img.load()
    for y in range(64):
        for x in range(64):
            d = math.hypot(x - 31.5, y - 31.5)
            l = lambert((x - 31.5) / 34, (y - 31.5) / 34)
            c = px[x, y]
            if l > 0.75:
                c = tone(c, 0.12)
            elif l < 0.35:
                c = tone(c, -0.12)
            if abs(d - 27) < 0.9:
                c = C("#2A2E34")
            if abs(d - 28.2) < 0.6:
                c = C("#8C949E")
            if d < 7:
                c = pick(ramp(C("#8B5A2B")), lambert((x - 31.5) / 7.5, (y - 31.5) / 7.5))
            elif d < 8:
                c = C("#22262B")
            px[x, y] = c
    for a in range(0, 360, 45):
        r = math.radians(a)
        rivet(img, 31 + math.cos(r) * 20, 31 + math.sin(r) * 20)
    return img


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
def vanilla_panel(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=C("#C6C6C6"))
    blk = C("#000000")
    d.line([(x + 2, y), (x + w - 4, y)], fill=blk)
    d.line([(x, y + 2), (x, y + h - 4)], fill=blk)
    d.line([(x + 3, y + h - 1), (x + w - 3, y + h - 1)], fill=blk)
    d.line([(x + w - 1, y + 3), (x + w - 1, y + h - 3)], fill=blk)
    for (px_, py_) in ((x + 1, y + 1), (x + w - 3, y + 1), (x + w - 2, y + 2), (x + 1, y + h - 3), (x + 2, y + h - 2),
                       (x + w - 2, y + h - 2)):
        put(img, px_, py_, blk)
    wht, gry = C("#FFFFFF"), C("#555555")
    d.rectangle([x + 2, y + 1, x + w - 4, y + 2], fill=wht)
    d.rectangle([x + 1, y + 2, x + 2, y + h - 4], fill=wht)
    put(img, x + 3, y + 3, wht)
    d.rectangle([x + 3, y + h - 3, x + w - 3, y + h - 2], fill=gry)
    d.rectangle([x + w - 3, y + 3, x + w - 2, y + h - 3], fill=gry)
    put(img, x + w - 4, y + h - 4, gry)
    # transparent corners
    for (px_, py_) in ((x, y), (x + 1, y), (x, y + 1), (x + w - 1, y), (x + w - 2, y), (x + w - 3, y),
                       (x + w - 1, y + 1), (x + w - 1, y + 2), (x, y + h - 1), (x + 1, y + h - 1),
                       (x + 2, y + h - 1), (x, y + h - 2), (x, y + h - 3), (x + w - 1, y + h - 1),
                       (x + w - 2, y + h - 1), (x + w - 1, y + h - 2)):
        put(img, px_, py_, (0, 0, 0, 0))


def slot(img, x, y, size=18):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + size - 1, y + size - 1], fill=C("#8B8B8B"))
    d.line([(x, y), (x + size - 2, y)], fill=C("#373737"))
    d.line([(x, y), (x, y + size - 2)], fill=C("#373737"))
    d.line([(x + 1, y + size - 1), (x + size - 1, y + size - 1)], fill=C("#FFFFFF"))
    d.line([(x + size - 1, y + 1), (x + size - 1, y + size - 1)], fill=C("#FFFFFF"))


def arrow_mask(w=24, h=17):
    m = []
    for y in range(h):
        for x in range(w):
            inside = False
            if 6 <= y <= 10 and x <= 14:
                inside = True
            if x >= 14:
                half = (w - 1 - x) * (8.5 / 9.5)
                if abs(y - 8) <= half:
                    inside = True
            if inside:
                m.append((x, y))
    return m


def flame_mask():
    m = []
    for y in range(14):
        for x in range(14):
            t = y / 13.0
            hw = 6.3 * math.sin(math.pi * min(1, t * 0.85 + 0.12)) ** 0.8
            cx = 6.5 + math.sin(t * 5) * 0.8 * (1 - t)
            if abs(x + 0.5 - cx - 0.5) <= hw and y >= 1:
                m.append((x, y))
    return m


def gui_cooking_pot():
    img = new(256)
    vanilla_panel(img, 0, 0, 176, 166)
    for row in range(2):
        for col in range(3):
            slot(img, 29 + col * 18, 16 + row * 18)
    slot(img, 47, 56)
    # bowl silhouette
    bw = C("#7A7A7A")
    for y in range(57, 73):
        for x in range(48, 64):
            lx, ly = x - 48 + 0.5, y - 57 + 0.5
            if ly >= 7 and ((lx - 8) / 7) ** 2 + ((ly - 7) / 6.5) ** 2 <= 1:
                put(img, x, y, bw)
            if 6 <= ly <= 8 and 1 <= lx <= 15:
                put(img, x, y, bw)
    # output slot 26x26
    slot(img, 119, 30, 26)
    # arrows
    for (x, y) in arrow_mask():
        put(img, 90 + x, 34 + y, C("#8B8B8B"))
    am = set(arrow_mask())
    for (x, y) in am:
        edge = any((x + dx, y + dy) not in am for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        put(img, 176 + x, y, C("#E0E0E0") if edge else C("#FFFFFF"))
    # flame
    fm = flame_mask()
    fs = set(fm)
    for (x, y) in fm:
        put(img, 93 + x, 54 + y, C("#8B8B8B"))
        t = y / 13.0
        c = C("#FFF3A0") if t > 0.75 else (C("#FFC53A") if t > 0.45 else C("#F47A1E"))
        cx = abs(x - 6.5)
        if cx < 2 and t > 0.55:
            c = C("#FFFFE0")
        edge = any((x + dx, y + dy) not in fs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            c = C("#C2410C") if t < 0.6 else C("#E86A10")
        put(img, 176 + x, 17 + y, c)
    for row in range(3):
        for col in range(9):
            slot(img, 7 + col * 18, 83 + row * 18)
    for col in range(9):
        slot(img, 7 + col * 18, 141)
    return img


def parchment(img, x0, y0, w, h, seed=0):
    rnd = random.Random(seed)
    px = img.load()
    base = C("#EAD8A8")
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            ex = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            c = base
            n = math.sin(x * 0.11 + y * 0.07) + math.sin(y * 0.19 - x * 0.05) * 0.6
            if n > 1.1:
                c = C("#F2E4BC")
            elif n < -1.1:
                c = C("#DCC690")
            if rnd.random() < 0.05:
                c = tone(c, rnd.choice((-0.05, 0.04)))
            if ex < 4:
                c = mix(c, C("#B08A50"), (4 - ex) / 6.0)
            px[x, y] = c


def wood_frame(img, x0, y0, w, h, t=7, seed=0):
    rnd = random.Random(seed)
    px = img.load()
    pal = ramp(C("#7A5230"))
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            ex = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            if ex >= t:
                continue
            horiz = min(y - y0, y0 + h - 1 - y) <= min(x - x0, x0 + w - 1 - x)
            a = x if horiz else y
            b = y if horiz else x
            g = math.sin(a * 0.3 + math.sin(b * 1.3) * 1.4)
            c = pal[1]
            if g > 0.8:
                c = pal[0]
            elif g < -0.8:
                c = pal[2]
            if rnd.random() < 0.05:
                c = tone(c, -0.08)
            if ex == 0:
                c = C("#2A1A0C")
            elif ex == 1:
                c = pal[0] if (y - y0 < h // 2 and x - x0 < w // 2) else pal[1]
            elif ex == t - 1:
                c = pal[3]
            px[x, y] = c
    for (cx, cy) in ((x0 + 3, y0 + 3), (x0 + w - 5, y0 + 3), (x0 + 3, y0 + h - 5), (x0 + w - 5, y0 + h - 5)):
        rect(img, cx, cy, 2, 2, C("#B8C0CA"))
        put(img, cx + 1, cy + 1, C("#5C646E"))
    # transparent rounded corners
    for (cx, cy) in ((x0, y0), (x0 + w - 1, y0), (x0, y0 + h - 1), (x0 + w - 1, y0 + h - 1)):
        put(img, cx, cy, (0, 0, 0, 0))


def icon_sapling(img, ox, oy):
    s = new(16)
    ellipse(s, 8, 15, 6, 2.5, ramp(C("#7A5230")))
    line(s, [(8, 14), (8, 7)], 1.5, STEM[1])
    leaf(s, 8, 8, -150, 6, 2.6, LEAF_LIGHT)
    leaf(s, 8, 9.5, -30, 6, 2.6, LEAF)
    leaf(s, 8, 7.5, -95, 4, 1.8, LEAF_LIGHT, vein=False)
    outline(s, "outer", C("#1E3A12"))
    img.alpha_composite(s, (ox, oy))


def icon_wheat(img, ox, oy):
    s = new(16)
    for dx in (-3, 0, 3):
        line(s, [(8 + dx * 0.3, 15), (8 + dx, 4)], 1, C("#B8963A"))
        for k in range(4):
            y = 3 + k * 1.6
            put(s, 8 + dx - 1, y + 1, C("#F2D27A"))
            put(s, 8 + dx + 1, y + 1.5, C("#D8B050"))
        put(s, 8 + dx, 2, C("#F2D27A"))
    rect(s, 6, 10, 5, 2, C("#C04A2A"))
    outline(s, "outer", C("#5A3E10"))
    img.alpha_composite(s, (ox, oy))


def icon_chef(img, ox, oy):
    s = new(16)
    line(s, [(10, 1), (8.5, 8)], 1.5, C("#B08050"))
    ellipse(s, 8, 9, 6.5, 2, ramp(C("#E08A2E")))
    body_ = new(16)

    def f(x, y):
        if 9 <= y <= 15 and 2 <= x <= 14:
            if y > 13 and (x < 3.5 or x > 12.5):
                return None
            return pick(POT, lambert((x - 8) / 7, (y - 12) / 8), (0.55, 0.2, -0.2))
        return None

    fill_fn(body_, f)
    rect(body_, 0, 10, 2, 2, C("#5C646E"))
    rect(body_, 14, 10, 2, 2, C("#5C646E"))
    rect(body_, 1, 9, 14, 1, C("#8C949E"))
    s.alpha_composite(body_)
    outline(s, "outer", C("#111317"))
    img.alpha_composite(s, (ox, oy))


def gui_farming_skills():
    img = new(256)
    parchment(img, 0, 0, 230, 200, seed=1)
    wood_frame(img, 0, 0, 230, 200, t=7, seed=2)
    d = ImageDraw.Draw(img)
    # title divider
    d.line([(20, 24), (209, 24)], fill=C("#9A7442"))
    d.line([(20, 25), (209, 25)], fill=C("#F6EACB"))
    lv = new(16)
    leaf(lv, 8, 8, -150, 6, 2.4, LEAF)
    leaf(lv, 8, 8, -30, 6, 2.4, LEAF_LIGHT)
    outline(lv, "inner")
    img.alpha_composite(lv, (107, 15))
    # skill row frame 200x24
    x0, y0 = 0, 200
    rect(img, x0, y0, 200, 24, C("#DFC892"))
    d.rectangle([x0, y0, x0 + 199, y0 + 23], outline=C("#6B4A2B"))
    d.line([(x0 + 1, y0 + 1), (x0 + 198, y0 + 1)], fill=C("#F6E8C4"))
    d.line([(x0 + 1, y0 + 1), (x0 + 1, y0 + 22)], fill=C("#F6E8C4"))
    d.line([(x0 + 2, y0 + 22), (x0 + 198, y0 + 22)], fill=C("#B8955E"))
    d.line([(x0 + 198, y0 + 2), (x0 + 198, y0 + 22)], fill=C("#B8955E"))
    d.rectangle([x0 + 3, y0 + 3, x0 + 20, y0 + 20], fill=C("#C9AE76"))
    d.line([(x0 + 3, y0 + 3), (x0 + 20, y0 + 3)], fill=C("#8E6C3C"))
    d.line([(x0 + 3, y0 + 3), (x0 + 3, y0 + 20)], fill=C("#8E6C3C"))
    # progress bars
    for (bx, full) in ((0, False), (100, True)):
        by = 224
        d.rectangle([bx, by, bx + 99, by + 7], fill=C("#3A2814"))
        if full:
            rect(img, bx + 1, by + 1, 98, 6, C("#5DBB33"))
            rect(img, bx + 1, by + 1, 98, 1, C("#A6EC76"))
            rect(img, bx + 1, by + 2, 98, 1, C("#7FD650"))
            rect(img, bx + 1, by + 5, 98, 1, C("#4A9A28"))
            rect(img, bx + 1, by + 6, 98, 1, C("#367A1C"))
            for x in range(bx + 4, bx + 99, 8):
                put(img, x, by + 3, C("#8FE060"))
        else:
            rect(img, bx + 1, by + 1, 98, 6, C("#6B5136"))
            rect(img, bx + 1, by + 1, 98, 1, C("#4A3622"))
            rect(img, bx + 1, by + 6, 98, 1, C("#7E6444"))
    # buttons
    for (bx, by, kind) in ((200, 200, "n"), (220, 200, "h"), (200, 220, "d")):
        fill = {"n": C("#9B7346"), "h": C("#B88C58"), "d": C("#8A8A8A")}[kind]
        lt = {"n": C("#C29A64"), "h": C("#E2BC84"), "d": C("#AAAAAA")}[kind]
        dk = {"n": C("#6B4A2B"), "h": C("#87633A"), "d": C("#666666")}[kind]
        brd = {"n": C("#2A1A0C"), "h": C("#FFF6C8"), "d": C("#3A3A3A")}[kind]
        rect(img, bx, by, 20, 20, fill)
        d.rectangle([bx, by, bx + 19, by + 19], outline=brd)
        d.line([(bx + 1, by + 1), (bx + 18, by + 1)], fill=lt)
        d.line([(bx + 1, by + 1), (bx + 1, by + 18)], fill=lt)
        d.line([(bx + 2, by + 18), (bx + 18, by + 18)], fill=dk)
        d.line([(bx + 18, by + 2), (bx + 18, by + 18)], fill=dk)
        g = {"n": C("#4CC23A"), "h": C("#7CEB5C"), "d": C("#7E8C78")}[kind]
        gl = {"n": C("#8EE87A"), "h": C("#C0FFA0"), "d": C("#A0A89C")}[kind]
        go = {"n": C("#1E5A14"), "h": C("#1E5A14"), "d": C("#4A4A4A")}[kind]
        rect(img, bx + 4, by + 8, 12, 4, go)
        rect(img, bx + 8, by + 4, 4, 12, go)
        rect(img, bx + 5, by + 9, 10, 2, g)
        rect(img, bx + 9, by + 5, 2, 10, g)
        rect(img, bx + 9, by + 5, 1, 4, gl)
        rect(img, bx + 5, by + 9, 4, 1, gl)
    icon_sapling(img, 0, 240)
    icon_wheat(img, 16, 240)
    icon_chef(img, 32, 240)
    return img


# --------------------------------------------------------------------------
# mod icon
# --------------------------------------------------------------------------
def mod_icon():
    S = 64
    img = new(S)
    bg = new(S)

    def fbg(x, y):
        cx = min(max(x, 8), S - 8)
        cy = min(max(y, 8), S - 8)
        if math.hypot(x - cx, y - cy) > 8:
            return None
        hill = 44 + 3 * math.sin(x * 0.12)
        if y > hill:
            c = C("#5FAE3A") if int(x / 3 + y / 2) % 5 else C("#4E9A2E")
            if y > hill + 9:
                c = C("#8A5A2E") if (int(x) + int(y)) % 7 else C("#73491F")
            return c
        return mix(C("#7EC8F0"), C("#D8F2FF"), y / 44)

    fill_fn(bg, fbg)
    # sun
    ellipse(bg, 52, 11, 5, 5, [C("#FFF6B0"), C("#FFE066"), C("#F7C840"), C("#F0B030")])
    outline(bg, "inner", C("#2E5A1A"))
    comp(img, bg)
    # produce behind the pot front
    veg = new(S)
    veg.alpha_composite(item_corn(), (2, 4))
    veg.alpha_composite(item_cabbage(), (17, 3))
    veg.alpha_composite(item_tomato(), (32, 9))
    veg.alpha_composite(item_strawberry().resize((24, 24), Image.NEAREST), (14, 16))
    comp(img, veg)
    pot = new(S)

    def fb(x, y):
        if 33 <= y <= 58 and 8 <= x <= 56:
            if y > 52:
                dx = max(0, abs(x - 32) - 18)
                dy = y - 52
                if dx * dx + dy * dy > 36:
                    return None
            nx = (x - 32) / 25
            c = pick(POT, lambert(nx * 0.95, (y - 46) / 30), (0.55, 0.2, -0.2))
            if int(y) == 39 and int(x) % 6 == 3:
                c = C("#B8C0CA")
            if int(y) == 40 and int(x) % 6 == 3:
                c = POT[3]
            if int(y) in (37, 51):
                c = tone(c, 0.25)
            return c
        return None

    fill_fn(pot, fb)
    outline(pot, "inner", C("#16181C"))
    rim = new(S)
    rect(rim, 5, 30, 54, 4, C("#8C949E"))
    rect(rim, 5, 30, 54, 1, C("#C0C8D2"))
    rect(rim, 5, 33, 54, 1, C("#5C646E"))
    rect(rim, 1, 36, 6, 6, C("#5C646E"))
    rect(rim, 57, 36, 6, 6, C("#5C646E"))
    rect(rim, 3, 38, 2, 2, C("#22262B"))
    rect(rim, 59, 38, 2, 2, C("#22262B"))
    outline(rim, "inner", C("#16181C"))
    comp(pot, rim)
    comp(img, pot)
    steam = new(S)
    for (x0, ph) in ((10, 0), (52, 2)):
        for y in range(10, 26):
            x = x0 + round(math.sin((y + ph) * 0.6) * 1.5)
            put(steam, x, y, (255, 255, 255, 170))
    comp(img, steam)
    return img.resize((128, 128), Image.NEAREST)


# --------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------
def build():
    out = {}
    items = {
        "rice": item_rice, "strawberry": item_strawberry, "cabbage": item_cabbage,
        "blackberry": item_blackberry, "tomato": item_tomato, "onion": item_onion, "corn": item_corn,
        "rice_seeds": item_rice_seeds, "strawberry_bush": item_strawberry_bush,
        "cabbage_seeds": item_cabbage_seeds, "blackberry_bush": item_blackberry_bush,
        "tomato_seeds": item_tomato_seeds, "onion_seeds": item_onion_seeds, "corn_seeds": item_corn_seeds,
        "knife": item_knife, "tomato_slices": item_tomato_slices, "cabbage_slices": item_cabbage_slices,
        "onion_slices": item_onion_slices, "vegetable_salad": item_vegetable_salad,
        "berry_salad": item_berry_salad, "vegetable_soup": item_vegetable_soup,
        "tomato_soup": item_tomato_soup, "onion_soup": item_onion_soup, "corn_soup": item_corn_soup,
        "rice_bowl": item_rice_bowl, "cooking_pot": item_cooking_pot,
    }
    for k, fn in items.items():
        out["textures/item/%s.png" % k] = fn
    crops = {"rice": crop_rice, "cabbage": crop_cabbage, "tomato": crop_tomato, "onion": crop_onion,
             "corn": crop_corn, "strawberry_bush": crop_strawberry, "blackberry_bush": crop_blackberry}
    for k, fn in crops.items():
        for s in range(4):
            out["textures/block/%s_stage%d.png" % (k, s)] = (lambda fn=fn, s=s: fn(s))
    blocks = {
        "cutting_board_top": block_cutting_board_top, "cutting_board_side": block_cutting_board_side,
        "cooking_pot_side": block_pot_side, "cooking_pot_bottom": block_pot_bottom,
        "cooking_pot_top_rim": block_pot_top_rim, "cooking_pot_inner": block_pot_inner,
        "cooking_pot_soup": block_pot_soup, "cooking_pot_handle": block_pot_handle,
        "cooking_pot_lid": block_pot_lid,
    }
    for k, fn in blocks.items():
        out["textures/block/%s.png" % k] = fn
    out["textures/gui/container/cooking_pot.png"] = gui_cooking_pot
    out["textures/gui/farming_skills.png"] = gui_farming_skills
    out["icon.png"] = mod_icon
    return out


def main():
    reg = build()
    for rel, fn in reg.items():
        img = fn()
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        path = os.path.join(ASSETS, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path, optimize=True)
    print("wrote %d textures to %s" % (len(reg), ASSETS))


if __name__ == "__main__":
    main()
