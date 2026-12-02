"""Extend the transparent banner canvas to full container width.

Scene keeps its exact size/position. Its own top gradient band is removed
(only fully-opaque pixels like the title and its shadow survive) and a single
gradient band is drawn across the whole canvas, so the band looks uniform.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'itch_page', 'banner.png')
TMP = os.path.join(ROOT, 'itch_page', 'banner_wide.png')
SCENE_W, SCENE_H = 630, 500

W, H = 1800, 500
GRAD_H = 150
BAND = (4, 8, 10)

# регенерируем сцену 630x500 (детерминированный генератор), затем расширяем
gen = os.path.join(ROOT, 'Tools', 'cover_gen_3d_alpha.py')
subprocess.run([sys.executable, gen], check=True, cwd=ROOT)

scene = Image.open(OUT).convert('RGBA')
assert scene.size == (SCENE_W, SCENE_H), scene.size

# убрать полупрозрачную полосу сцены (буквы/тени остаются: alpha 255)
spx = scene.load()
removed = 0
for y in range(GRAD_H):
    for x in range(SCENE_W):
        r, g, b, a = spx[x, y]
        if 0 < a < 250:
            spx[x, y] = (r, g, b, 0)
            removed += 1
print('band pixels removed from scene:', removed)

out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(out)
for y in range(GRAD_H):
    a = int(210 * (1 - y / GRAD_H) ** 1.6)
    d.line([(0, y), (W, y)], fill=BAND + (a,))

ox = (W - SCENE_W) // 2
out.alpha_composite(scene, (ox, 0))
out.save(TMP, 'PNG')
print('saved', TMP, out.size)
