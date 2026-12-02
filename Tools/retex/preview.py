"""Compose an offline preview of a level scene from the recolored tiles.

Reads the three tilemaps (Background/Ground/Walls) from a .unity scene,
renders each tile sprite from its .aseprite source, layers entities on top
and writes a PNG for quick visual checks (no Unity needed).
"""
import json
import math
import os
import re
import sys

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'retex'))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'LevelGen'))
from ase import Sprite  # noqa: E402
from build_scenes import split_docs  # noqa: E402

TILE = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Sprites', 'Tiles')
SCENE = sys.argv[1] if len(sys.argv) > 1 else 'Level_2_3'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
    os.environ['TEMP'], 'opencode', 'preview_%s.png' % SCENE)

# ---------------------------------------------------------------- tile art
TILE_DIR = {}


def load_tile_sprites():
    """sprite name -> RGBA PIL image (sprite-sized, cels placed at their bounds)."""
    out = {}
    for d, _, fs in os.walk(TILE):
        for fn in fs:
            if fn.endswith('.aseprite'):
                name = fn[:-9]
                sp = Sprite.load(os.path.join(d, fn))
                img = Image.new('RGBA', (sp.w, sp.h), (0, 0, 0, 0))
                for cel in sp.frames[0].cels():
                    ci = Image.new('RGBA', (cel.w, cel.h), (0, 0, 0, 0))
                    ci.putdata([tuple(p) for p in cel.pixels])
                    img.alpha_composite(ci, (cel.x, cel.y))
                out[name] = img
    return out


SPRITES = load_tile_sprites()

# ------------------------------------------------------------ scene parse
raw = open(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', SCENE + '.unity'),
           encoding='utf-8', errors='replace').read()
head, docs = split_docs(raw)
by_name = {}
for d in docs:
    if d['cls'] == '1':
        m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
        if m:
            by_name.setdefault(m.group(1), d['fid'])
tm = {}
for d in docs:
    if d['cls'] == '1839735485':
        go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
        for nm in ('Ground', 'Walls', 'Background'):
            if by_name.get(nm) == go:
                tm[nm] = d

# sprite guid -> name (via Tile .asset m_Sprite refs)
sg = {}
for d, _, fs in os.walk(TILE):
    for fn in fs:
        if fn.endswith('.asset'):
            t = open(os.path.join(d, fn), encoding='utf-8', errors='replace').read()
            m = re.search(r'm_Sprite: \{fileID: -?\d+, guid: (\w+)', t)
            if m:
                sg[m.group(1)] = fn[:-6]

layers = {}
for nm, d in tm.items():
    body = d['body']
    tiles = re.findall(
        r'- first: \{x: (-?\d+), y: (-?\d+), z: 0\}\n    second:\n'
        r'      serializedVersion: 2\n      m_TileIndex: (\d+)\n      m_TileSpriteIndex: (\d+)', body)
    spr_arr = re.findall(r'm_TileSpriteArray:.*?(?=m_TileColorArray)', body, re.S)[0]
    sprites = re.findall(r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 3\}', spr_arr)
    grid = {}
    for x, y, ti, si in tiles:
        fid, guid = sprites[int(si)]
        grid[(int(x), int(y))] = sg.get(guid, '?')
    layers[nm] = grid

# ------------------------------------------------------------- level data
data = None
for f in ('picked_easy.json', 'picked_medium.json', 'picked_hard.json'):
    p = os.path.join(ROOT, 'Tools', 'LevelGen', f)
    if not os.path.exists(p):
        continue
    for lv in json.load(open(p, encoding='utf-8')):
        if lv['scene'] == SCENE:
            data = lv
if data is None:  # Level_1_1: read prefab instance positions from the scene
    data = None

# ------------------------------------------------------------ composition
S = 3  # px per game-unit
if data:
    walls = {tuple(c) for c in data['walls']}
    xs = [c[0] for c in walls]
    ys = [c[1] for c in walls]
    bx, by = min(xs) - 2, min(ys) - 2
    w = (max(xs) - min(xs) + 5)
    h = (max(ys) - min(ys) + 5)
else:
    allc = set()
    for g in layers.values():
        allc |= set(g)
    xs = [c[0] for c in allc]
    ys = [c[1] for c in allc]
    bx, by = min(xs), min(ys)
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1

img = Image.new('RGBA', (w * 16 * S, h * 16 * S), (8, 12, 16, 255))


def blit(tile_img, gx, gy):
    px = (gx - bx) * 16 * S
    py = (by + h - 1 - gy) * 16 * S  # unity y-up
    img.alpha_composite(tile_img.resize((16 * S, 16 * S), Image.NEAREST), (px, py))


for nm in ('Background', 'Ground', 'Walls'):
    for (x, y), name in layers[nm].items():
        spr = SPRITES.get(name)
        if spr:
            blit(spr, x, y)

# entities
def world_to_px(wx, wy):
    return ((wx - bx) * 16 * S, (by + h - wy) * 16 * S)


ENT = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Sprites', 'Entities')


def ent_img(base):
    return Image.open(os.path.join(ENT, base)).convert('RGBA')


if data:
    # finish pad
    fx, fy = data['finish'][0] + 0.5, data['finish'][1] + 0.5
    px, py = world_to_px(fx, fy)
    fimg = ent_img('Finish_2.png').resize((16 * S, 16 * S), Image.NEAREST)
    img.alpha_composite(fimg, (int(px) - 8 * S, int(py) - 8 * S))
    # hazards
    for hz in data['hazards']:
        px, py = world_to_px(hz[0] + 0.5, hz[1] + 0.5)
        himg = ent_img('ShortCircuit_1.png').resize((16 * S, 16 * S), Image.NEAREST)
        img.alpha_composite(himg, (int(px) - 8 * S, int(py) - 8 * S))
    # player + glow
    sx, sy = data['start'][0] + 0.5, data['start'][1] + 0.5
    px, py = world_to_px(sx, sy)
    glow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    gd = ImageDraw_dummy = None
    from PIL import ImageDraw
    gd = ImageDraw.Draw(glow)
    gd.ellipse([px - 26 * S, py - 26 * S, px + 26 * S, py + 26 * S],
               fill=(40, 160, 190, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(10 * S))
    img.alpha_composite(glow)
    pimg = ent_img('Player_1.png').resize((16 * S, 16 * S), Image.NEAREST)
    img.alpha_composite(pimg, (int(px) - 8 * S, int(py) - 8 * S))

img.save(OUT)
print('saved', OUT, img.size)
