"""itch.io page theme assets for Short Cut.

Outputs (into itch_page/):
  banner.png     1280x420  wide hero banner, TRANSPARENT background:
                           floating 3D maze blocks + glow, no floor, no bg
  background.png 256x256   seamless tileable dark PCB texture
  embed_bg.png   1280x720  image behind the game iframe (dark, vignette)

Theme colors for itch Customize page -> Theme:
  bg    #080c10
  bg2   #0f1c16
  text  #d8e8de
  link  #46ff9c
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'LevelGen'))
from slide import load_level  # noqa: E402

LEVEL = os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', 'Level_3_3.unity')
OUT = os.path.join(ROOT, 'itch_page')

BG = (8, 12, 16)
FLOOR = (12, 24, 20)
GRID = (26, 58, 46)
WALL_TOP = (34, 168, 112)
WALL_EDGE = (170, 255, 210)
CHARGE = (120, 255, 250)
PELLET = (90, 255, 240)
FINISH = (70, 255, 156)
HAZARD = (255, 70, 70)
WALL_H = 0.95
INSET = 0.07


def norm(v):
    l = math.sqrt(sum(c * c for c in v))
    return tuple(c / l for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def fog(color, zc, dist, strength=0.45, start=5.0, span=14.0):
    t = max(0.0, min(1.0, (zc - (dist - start)) / span)) * strength
    return tuple(int(c * (1 - t) + b * t) for c, b in zip(color, BG))


def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


board = load_level(LEVEL)
solution = board.solve()
path = solution['path']
bw, bh = board.w, board.h
solid = set(board.walls)
for x in range(-1, bw + 1):
    solid.add((x, -1))
    solid.add((x, bh))
for y in range(-1, bh + 1):
    solid.add((-1, y))
    solid.add((bw, y))


def render_scene(W, H, elev_deg, yaw_deg, dist, foc_k, screen_cy, board_center_u=0.5,
                 fog_strength=0.45, transparent_bg=False, light_dir=(-0.5, -0.6, 0.9)):
    elev, yaw = math.radians(elev_deg), math.radians(yaw_deg)
    target = (bw / 2.0, bh / 2.0, 0.0)
    P = (target[0] + dist * math.sin(yaw) * math.cos(elev),
         target[1] - dist * math.cos(yaw) * math.cos(elev),
         dist * math.sin(elev))
    F = norm((target[0] - P[0], target[1] - P[1], target[2] - P[2]))
    R = norm(cross(F, (0, 0, 1)))
    U = cross(R, F)
    FOC = W * foc_k
    LIGHT = norm(light_dir)

    def proj(p):
        d = (p[0] - P[0], p[1] - P[1], p[2] - P[2])
        return (W / 2.0 + FOC * dot(d, R) / dot(d, F) + (board_center_u - 0.5) * W,
                screen_cy - FOC * dot(d, U) / dot(d, F), dot(d, F))

    def scale_at(zc, world_r):
        return FOC * world_r / zc

    bg_px = (0, 0, 0, 0) if transparent_bg else BG + (255,)
    canvas = Image.new('RGBA', (W, H), bg_px)
    draw = ImageDraw.Draw(canvas)

    if True:
        floor_pts = [proj((x, y, 0))[:2] for x, y in
                     ((-1, -1), (bw + 1, -1), (bw + 1, bh + 1), (-1, bh + 1))]
        draw.polygon(floor_pts, fill=FLOOR + (255,))
        for x in range(-1, bw + 2):
            a = proj((x, -1, 0))[:2]
            b = proj((x, bh + 1, 0))[:2]
            draw.line([a, b], fill=GRID + (255,), width=2)
        for y in range(-1, bh + 2):
            a = proj((-1, y, 0))[:2]
            b = proj((bw + 1, y, 0))[:2]
            draw.line([a, b], fill=GRID + (255,), width=2)

    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    for (x, y) in solid:
        pts = [proj((x + 0.55 + dx, y - 0.35 + dy, 0))[:2] for dx, dy in
               ((0.07, 0.07), (0.93, 0.07), (0.93, 0.93), (0.07, 0.93))]
        sd.polygon(pts, fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(9))
    canvas = Image.alpha_composite(canvas, shadow)
    draw = ImageDraw.Draw(canvas)

    def cell_depth(c):
        return dot((c[0] + 0.5 - P[0], c[1] + 0.5 - P[1], 0 - P[2]), F)

    fs = 0.0 if transparent_bg else fog_strength
    for (x, y) in sorted(solid, key=lambda c: -cell_depth(c)):
        nW, nE = (x - 1, y) in solid, (x + 1, y) in solid
        nS, nN = (x, y - 1) in solid, (x, y + 1) in solid
        x0 = x if nW else x + INSET
        x1 = x + 1 if nE else x + 1 - INSET
        y0 = y if nS else y + INSET
        y1 = y + 1 if nN else y + 1 - INSET
        top = [(x0, y0, WALL_H), (x1, y0, WALL_H), (x1, y1, WALL_H), (x0, y1, WALL_H)]
        bot = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        faces = [
            ((0, -1, 0), [bot[0], bot[1], top[1], top[0]], (cx, y0, WALL_H / 2), nS),
            ((0, 1, 0), [bot[2], bot[3], top[3], top[2]], (cx, y1, WALL_H / 2), nN),
            ((-1, 0, 0), [bot[3], bot[0], top[0], top[3]], (x0, cy, WALL_H / 2), nW),
            ((1, 0, 0), [bot[1], bot[2], top[2], top[1]], (x1, cy, WALL_H / 2), nE),
        ]
        for n, verts, ctr, touching in faces:
            if touching:
                continue
            if dot(n, (P[0] - ctr[0], P[1] - ctr[1], P[2] - ctr[2])) <= 0:
                continue
            k = 0.34 + 0.4 * max(0.0, dot(n, LIGHT))
            pts = [proj(v)[:2] for v in verts]
            zc = proj(ctr)[2]
            draw.polygon(pts, fill=fog(shade(WALL_TOP, k), zc, dist, fs) + (255,))
        tpts = [proj(v) for v in top]
        zc = tpts[0][2]
        draw.polygon([p[:2] for p in tpts], fill=fog(WALL_TOP, zc, dist, fs) + (255,))
        for i, touching in ((0, nS), (1, nE), (2, nN), (3, nW)):
            if touching:
                continue
            a = tpts[i][:2]
            b = tpts[(i + 1) % 4][:2]
            draw.line([a, b], fill=fog(WALL_EDGE, zc, dist, fs) + (255,), width=2)

    glow = Image.new('RGB', (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)

    def dot_at(world, world_r, color, core=(255, 255, 255)):
        sx, sy, zc = proj(world)
        r = max(1.0, scale_at(zc, world_r))
        gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=color)
        rc = r * 0.45
        gd.ellipse([sx - rc, sy - rc, sx + rc, sy + rc], fill=core)

    samples = []
    for a, b2 in zip(path, path[1:]):
        ax, ay = a[0] + 0.5, a[1] + 0.5
        bx, by = b2[0] + 0.5, b2[1] + 0.5
        steps = int(max(abs(bx - ax), abs(by - ay)) / 0.5)
        for i in range(steps):
            t = i / steps
            samples.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    samples.append((path[-1][0] + 0.5, path[-1][1] + 0.5))
    for sx_, sy_ in samples:
        dot_at((sx_, sy_, 0.12), 0.07, PELLET)

    for hz in board.hazards:
        dot_at((hz[0] + 0.5, hz[1] + 0.5, 0.2), 0.26, HAZARD, core=(255, 200, 200))

    fx, fy = path[-1][0] + 0.5, path[-1][1] + 0.5
    dot_at((fx, fy, 0.05), 0.5, (40, 160, 100))

    sx0c, sy0c = path[0][0] + 0.5, path[0][1] + 0.5
    charge_world = (sx0c, sy0c, 0.6)
    dot_at(charge_world, 1.5, (40, 120, 140))
    dot_at(charge_world, 0.95, CHARGE, core=(255, 255, 255))

    def composite_glow(im):
        if transparent_bg:
            r, g, b = im.split()
            alpha = ImageChops.lighter(ImageChops.lighter(r, g), b)
            rgba = Image.merge('RGBA', (r, g, b, alpha))
            return Image.alpha_composite(canvas, rgba)
        return ImageChops.add(canvas.convert('RGB'), im, scale=1.0).convert('RGBA')

    big = glow.filter(ImageFilter.GaussianBlur(18))
    small = glow.filter(ImageFilter.GaussianBlur(5))
    canvas = composite_glow(big)
    canvas = composite_glow(small)
    canvas = composite_glow(glow)

    cx_, cy_, czc = proj(charge_world)
    rr = scale_at(czc, 0.95)
    body = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    for i in range(28):
        t = i / 28
        r = rr * (1 - t)
        col = (int(120 + 135 * t), 255, 255)
        bd.ellipse([cx_ - r * 0.9, cy_ - r, cx_ + r * 0.9, cy_ + r], fill=col + (255,))
    body = body.filter(ImageFilter.GaussianBlur(1.2))
    canvas = Image.alpha_composite(canvas, body)
    return canvas


# ---------------- banner 1280x420 (transparent) ----------------
banner = render_scene(1280, 420, elev_deg=42, yaw_deg=28, dist=29, foc_k=1.0,
                      screen_cy=310, board_center_u=0.66, transparent_bg=True)
banner.save(os.path.join(OUT, 'banner.png'), 'PNG')
print('banner saved (transparent)')

# ---------------- tileable background 256x256 ----------------
TS = 256
tile = Image.new('RGB', (TS, TS), (10, 16, 13))
td = ImageDraw.Draw(tile)
for i in range(0, TS + 1, 32):
    td.line([(0, i % TS), (TS - 1, i % TS)], fill=(15, 28, 23))
    td.line([(i % TS, 0), (i % TS, TS - 1)], fill=(15, 28, 23))
traces = [(20, 40, 130, 40), (150, 90, 240, 90), (60, 150, 60, 230), (180, 160, 180, 250)]
for (x0, y0, x1, y1) in traces:
    col = (24, 52, 42)
    if y0 == y1:
        for x in (x0, x0 - TS):
            td.line([(x, y0), (x + (x1 - x0), y1)], fill=col, width=3)
    else:
        for y in (y0, y0 - TS):
            td.line([(x0, y), (x1, y + (y1 - y0))], fill=col, width=3)
    td.ellipse([x0 - 4, y0 - 4, x0 + 4, y0 + 4], outline=(32, 70, 56), width=2)
for (vx, vy) in ((96, 8), (224, 120), (32, 200), (160, 40)):
    td.ellipse([vx - 3, vy - 3, vx + 3, vy + 3], outline=(36, 78, 62), width=2)
tile.save(os.path.join(OUT, 'background.png'), 'PNG')
print('background saved')

# ---------------- embed bg 1280x720 ----------------
base_path = os.path.join(OUT, 'cover_base.png')
if os.path.exists(base_path):
    base = Image.open(base_path).convert('RGB')
else:
    base = render_scene(1280, 720, elev_deg=50, yaw_deg=22, dist=27, foc_k=1.02,
                        screen_cy=370, board_center_u=0.5).convert('RGB')
embed = base.resize((1280, 720), Image.LANCZOS)
dark = Image.new('RGB', (1280, 720), BG)
embed = Image.blend(embed, dark, 0.62)
mask = Image.new('L', (1280, 720), 0)
ImageDraw.Draw(mask).ellipse([-160, -120, 1280 + 160, 720 + 120], fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(160))
embed = Image.composite(embed, dark, mask)
embed.save(os.path.join(OUT, 'embed_bg.png'), 'PNG')
print('embed_bg saved')
