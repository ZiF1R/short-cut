"""Rebuild itch_page/banner.png = cover art (base + title) with the background
removed geometrically: everything outside the projected board quad becomes
transparent (soft skirt), glow/bright pixels stay opaque."""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'LevelGen'))
from slide import load_level  # noqa: E402

FONT = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Fonts', 'PressStart2P', 'PressStart2P-Regular.ttf')
BASE = os.path.join(ROOT, 'itch_page', 'cover_base.png')
OUT = os.path.join(ROOT, 'itch_page', 'banner.png')

board = load_level(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', 'Level_3_3.unity'))
bw, bh = board.w, board.h

# ---- replicate the camera of Tools/cover_gen_3d.py ----
W, H = 1260, 1000            # 2x supersample canvas
elev = math.radians(50)
yaw = math.radians(22)
dist = 27.0
target = (bw / 2.0, bh / 2.0, 0.0)
P = (target[0] + dist * math.sin(yaw) * math.cos(elev),
     target[1] - dist * math.cos(yaw) * math.cos(elev),
     dist * math.sin(elev))
F = (target[0] - P[0], target[1] - P[1], target[2] - P[2])
fl = math.sqrt(F[0]**2 + F[1]**2 + F[2]**2)
F = (F[0]/fl, F[1]/fl, F[2]/fl)
Rv = (F[1]*1 - F[2]*0, F[2]*0 - F[0]*1, F[0]*0 - F[1]*0)   # cross(F, (0,0,1))
rl = math.sqrt(Rv[0]**2 + Rv[1]**2 + Rv[2]**2)
R = (Rv[0]/rl, Rv[1]/rl, Rv[2]/rl)
U = (R[1]*F[2] - R[2]*F[1], R[2]*F[0] - R[0]*F[2], R[0]*F[1] - R[1]*F[0])
FOC = W * 1.12
SCY = H * 0.57


def proj(x, y, z):
    d = (x - P[0], y - P[1], z - P[2])
    xc = d[0]*R[0] + d[1]*R[1] + d[2]*R[2]
    yc = d[0]*U[0] + d[1]*U[1] + d[2]*U[2]
    zc = d[0]*F[0] + d[1]*F[1] + d[2]*F[2]
    return (W/2.0 + FOC*xc/zc, SCY - FOC*yc/zc)


corners3d = [(-1, -1, 0), (bw + 1, -1, 0), (bw + 1, bh + 1, 0), (-1, bh + 1, 0)]
top3d = [(x, y, 0.95) for (x, y) in ((-1, -1), (bw + 1, -1), (bw + 1, bh + 1), (-1, bh + 1))]
pts2d = [(x/2.0, y/2.0) for (x, y) in [proj(p[0], p[1], p[2]) for p in corners3d + top3d]]


def hull(points):
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def half(pts):
        out = []
        for p in pts:
            while len(out) >= 2 and \
                    (out[-1][0]-out[-2][0])*(p[1]-out[-2][1]) - (out[-1][1]-out[-2][1])*(p[0]-out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out

    lower = half(pts)
    upper = half(pts[::-1])
    return lower[:-1] + upper[:-1]


quad_final = hull(pts2d)
print('board silhouette (630x500):', [(round(a), round(b)) for a, b in quad_final])

# ---- compose base + title (identical to cover_gen_3d.py) ----
img = Image.open(BASE).convert('RGB')
d = ImageDraw.Draw(img)
f2 = ImageFont.truetype(FONT, 34)
GREEN = (70, 255, 156)
SHADOW = (2, 12, 8)


def centered(text, font, y, color):
    w = d.textlength(text, font=font)
    x = (img.width - w) / 2
    d.text((x + 3, y + 3), text, font=font, fill=SHADOW)
    d.text((x, y), text, font=font, fill=color)


centered('SHORT CUT', f2, 26, GREEN)

# ---- alpha: opaque inside board quad (+soft skirt), bright glow always opaque ----
mask = Image.new('L', (img.width, img.height), 0)
md = ImageDraw.Draw(mask)
md.polygon(quad_final, fill=255)
soft = mask.filter(ImageFilter.GaussianBlur(14))
soft = ImageChops.subtract(soft, mask)          # только внешняя юбка
soft = soft.point(lambda v: int(v * 0.85))
alpha = ImageChops.add(mask, soft)

lum = img.convert('L')
bright = lum.point(lambda v: 255 if v >= 95 else (int((v - 60) / 35 * 255) if v >= 60 else 0))
alpha = ImageChops.lighter(alpha, bright)

rgba = img.convert('RGBA')
rgba.putalpha(alpha)
rgba.save(OUT, 'PNG')
print('saved', OUT, rgba.size)
