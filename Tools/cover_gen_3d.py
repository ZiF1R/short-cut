"""3D-style cover for Escape From Labyrinth (Pac-Man-like hero shot).

Renders the Level_3_3 board as a real perspective scene:
  * walls are extruded PCB blocks (top + lit sides), shadows on the floor
  * camera elevated and yawed, distance fog
  * the optimal solution is drawn as glowing pellets from the charge to the pad
  * bloom + vignette, supersampled 2x then downscaled to 630x500

Usage:  python cover_gen_3d.py
Output: itch_page/cover.png (title included)
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'LevelGen'))
from slide import load_level  # noqa: E402

LEVEL = os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', 'Level_3_3.unity')
FONT = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Fonts', 'PressStart2P', 'PressStart2P-Regular.ttf')
OUT = os.path.join(ROOT, 'itch_page', 'cover.png')

FINAL_W, FINAL_H = 630, 500
S = 2                       # supersampling
W, H = FINAL_W * S, FINAL_H * S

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


LIGHT = norm((-0.5, -0.6, 0.9))

# ---------------- level ----------------
board = load_level(LEVEL)
solution = board.solve()
path = solution['path']                     # cells, start -> finish
bw, bh = board.w, board.h
solid = set(board.walls)
for x in range(-1, bw + 1):
    solid.add((x, -1))
    solid.add((x, bh))
for y in range(-1, bh + 1):
    solid.add((-1, y))
    solid.add((bw, y))

# ---------------- camera ----------------
target = (bw / 2.0, bh / 2.0, 0.0)
elev = math.radians(50)
yaw = math.radians(22)
dist = 27.0
P = (target[0] + dist * math.sin(yaw) * math.cos(elev),
     target[1] - dist * math.cos(yaw) * math.cos(elev),
     dist * math.sin(elev))
F = norm((target[0] - P[0], target[1] - P[1], target[2] - P[2]))
R = norm(cross(F, (0, 0, 1)))
U = cross(R, F)
FOC = W * 1.02
SCREEN_CY = H * 0.52


def proj(p):
    d = (p[0] - P[0], p[1] - P[1], p[2] - P[2])
    xc = dot(d, R)
    yc = dot(d, U)
    zc = dot(d, F)
    return (W / 2.0 + FOC * xc / zc, SCREEN_CY - FOC * yc / zc, zc)


def scale_at(zc, world_r):
    return FOC * world_r / zc


def fog(color, zc):
    t = max(0.0, min(1.0, (zc - (dist - 5.0)) / 14.0)) * 0.45
    return tuple(int(c * (1 - t) + b * t) for c, b in zip(color, BG))


def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


canvas = Image.new('RGB', (W, H), BG)
draw = ImageDraw.Draw(canvas)

# ---------------- floor ----------------
floor_pts = [proj((x, y, 0))[:2] for x, y in
             ((-1, -1), (bw + 1, -1), (bw + 1, bh + 1), (-1, bh + 1))]
draw.polygon(floor_pts, fill=FLOOR)
for x in range(-1, bw + 2):
    a = proj((x, -1, 0))[:2]
    b = proj((x, bh + 1, 0))[:2]
    draw.line([a, b], fill=GRID, width=S)
for y in range(-1, bh + 2):
    a = proj((-1, y, 0))[:2]
    b = proj((bw + 1, y, 0))[:2]
    draw.line([a, b], fill=GRID, width=S)

# ---------------- soft shadows ----------------
shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
off = (0.55, -0.35)
for (x, y) in solid:
    pts = [proj((x + off[0] + dx, y + off[1] + dy, 0))[:2] for dx, dy in
           ((INSET, INSET), (1 - INSET, INSET), (1 - INSET, 1 - INSET), (INSET, 1 - INSET))]
    sd.polygon(pts, fill=(0, 0, 0, 170))
shadow = shadow.filter(ImageFilter.GaussianBlur(9 * S))
canvas = Image.alpha_composite(canvas.convert('RGBA'), shadow).convert('RGB')
draw = ImageDraw.Draw(canvas)

# ---------------- walls: painter's order (far -> near) ----------------
def cell_depth(c):
    return dot((c[0] + 0.5 - P[0], c[1] + 0.5 - P[1], 0 - P[2]), F)


def is_solid(c):
    return c in solid


# walls merge into continuous blocks: a side touching another wall gets no
# inset, no face and no outline; only exterior sides keep the dark groove
for (x, y) in sorted(solid, key=lambda c: -cell_depth(c)):
    nW, nE = is_solid((x - 1, y)), is_solid((x + 1, y))
    nS, nN = is_solid((x, y - 1)), is_solid((x, y + 1))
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
        draw.polygon(pts, fill=fog(shade(WALL_TOP, k), zc))
    tpts = [proj(v) for v in top]
    zc = tpts[0][2]
    draw.polygon([p[:2] for p in tpts], fill=fog(WALL_TOP, zc))
    edges = [(0, 0, nS), (1, 1, nE), (2, 2, nN), (3, 3, nW)]
    for i, j, touching in edges:
        if touching:
            continue
        a = tpts[i][:2]
        b = tpts[(j + 1) % 4][:2]
        draw.line([a, b], fill=fog(WALL_EDGE, zc), width=2 * S)

# ---------------- glow layer (pellets, charge, pad, hazards) ----------------
glow = Image.new('RGB', (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)


def dot_at(world, world_r, color, core=(255, 255, 255)):
    sx, sy, zc = proj(world)
    r = max(1.0, scale_at(zc, world_r))
    gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=color)
    rc = r * 0.45
    gd.ellipse([sx - rc, sy - rc, sx + rc, sy + rc], fill=core)


# pellets along the solution path
samples = []
for a, b in zip(path, path[1:]):
    ax, ay = a[0] + 0.5, a[1] + 0.5
    bx, by = b[0] + 0.5, b[1] + 0.5
    steps = int(max(abs(bx - ax), abs(by - ay)) / 0.5)
    for i in range(steps):
        t = i / steps
        samples.append((ax + (bx - ax) * t, ay + (by - ay) * t))
samples.append((path[-1][0] + 0.5, path[-1][1] + 0.5))
for sx_, sy_ in samples:
    dot_at((sx_, sy_, 0.12), 0.07, PELLET)

# hazards: red glowing shorts on the floor
for hz in board.hazards:
    dot_at((hz[0] + 0.5, hz[1] + 0.5, 0.2), 0.26, HAZARD, core=(255, 200, 200))

# finish pad
fx, fy = path[-1][0] + 0.5, path[-1][1] + 0.5
pad = [(fx - 0.32, fy - 0.32, 0.03), (fx + 0.32, fy - 0.32, 0.03),
       (fx + 0.32, fy + 0.32, 0.03), (fx - 0.32, fy + 0.32, 0.03)]
pad_pts = [proj(v)[:2] for v in pad]
draw.polygon(pad_pts, fill=(14, 60, 42))
draw.line(pad_pts + [pad_pts[0]], fill=FINISH, width=3 * S)
dot_at((fx, fy, 0.05), 0.5, (40, 160, 100))

# charge: big glowing sphere at the start
sx0, sy0 = path[0][0] + 0.5, path[0][1] + 0.5
charge_world = (sx0, sy0, 0.6)
dot_at(charge_world, 1.5, (40, 120, 140))
dot_at(charge_world, 0.95, CHARGE, core=(255, 255, 255))

# bloom
big = glow.filter(ImageFilter.GaussianBlur(18 * S))
small = glow.filter(ImageFilter.GaussianBlur(5 * S))
canvas = ImageChops.add(canvas, big, scale=1.0)
canvas = ImageChops.add(canvas, small, scale=1.0)
canvas = ImageChops.add(canvas, glow, scale=1.0)

# charge body: shaded sphere on top
cx_, cy_, czc = proj(charge_world)
rr = scale_at(czc, 0.95)
body = Image.new('RGBA', (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(body)
steps = 28
for i in range(steps):
    t = i / steps
    r = rr * (1 - t)
    col = (int(120 + 135 * t), int(255), int(255))
    bd.ellipse([cx_ - r * 0.9, cy_ - r, cx_ + r * 0.9, cy_ + r], fill=col + (255,))
body = body.filter(ImageFilter.GaussianBlur(1.2 * S))
canvas = Image.alpha_composite(canvas.convert('RGBA'), body).convert('RGB')

# ---------------- final: downscale, vignette, title ----------------
img = canvas.resize((FINAL_W, FINAL_H), Image.LANCZOS)

mask = Image.new('L', (FINAL_W, FINAL_H), 0)
ImageDraw.Draw(mask).ellipse([-90, -70, FINAL_W + 90, FINAL_H + 70], fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(110))
img = Image.composite(img, Image.new('RGB', (FINAL_W, FINAL_H), (3, 5, 8)), mask)

top = Image.new('RGBA', (FINAL_W, 150), (0, 0, 0, 0))
td = ImageDraw.Draw(top)
for y in range(150):
    td.line([(0, y), (FINAL_W, y)], fill=(4, 8, 10, int(210 * (1 - y / 150) ** 1.6)))
full = Image.new('RGBA', (FINAL_W, FINAL_H), (0, 0, 0, 0))
full.paste(top, (0, 0))
img = Image.alpha_composite(img.convert('RGBA'), full)

d = ImageDraw.Draw(img)
f1 = ImageFont.truetype(FONT, 22)
f2 = ImageFont.truetype(FONT, 34)
GREEN = (70, 255, 156, 255)
SHADOW = (2, 12, 8, 255)


def centered(text, font, y, color):
    w = d.textlength(text, font=font)
    x = (FINAL_W - w) / 2
    d.text((x + 3, y + 3), text, font=font, fill=SHADOW)
    d.text((x, y), text, font=font, fill=color)


centered('SHORT CUT', f2, 26, GREEN)

img.convert('RGB').save(OUT, 'PNG')
print('saved', OUT, img.size, 'path cells', len(path), 'hazards', len(board.hazards))
