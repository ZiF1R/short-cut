"""Generate itch.io page screenshots (1280x720) from level scenes.

Composites the three tilemaps + entities exactly like the game (bloom-like
glows around Player / ShortCircuits / Finish) and centers the board on a
#080c10 canvas.

Usage:  python shots.py            # all four page levels -> itch_page/
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'retex'))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'LevelGen'))
from ase import Sprite  # noqa: E402
from build_scenes import split_docs  # noqa: E402

TILE = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Sprites', 'Tiles')
ENT = os.path.join(ROOT, 'Assets', '_Game', 'GameAssets', 'Sprites', 'Entities')
OUT = os.path.join(ROOT, 'itch_page')
CANVAS = (1280, 720)
BG = (8, 12, 16, 255)

PICKED = {}
for f in ('picked_easy.json', 'picked_medium.json', 'picked_hard.json'):
    p = os.path.join(ROOT, 'Tools', 'LevelGen', f)
    if os.path.exists(p):
        for lv in json.load(open(p, encoding='utf-8')):
            PICKED[lv['scene']] = lv

PREFAB = {'player': 'e96ff6f6', 'finish': '30db4062', 'hazard': 'b1b7cb83'}


def load_tile_sprites():
    out = {}
    for d, _, fs in os.walk(TILE):
        for fn in fs:
            if fn.endswith('.aseprite'):
                sp = Sprite.load(os.path.join(d, fn))
                img = Image.new('RGBA', (sp.w, sp.h), (0, 0, 0, 0))
                for cel in sp.frames[0].cels():
                    ci = Image.new('RGBA', (cel.w, cel.h), (0, 0, 0, 0))
                    ci.putdata([tuple(p) for p in cel.pixels])
                    img.alpha_composite(ci, (cel.x, cel.y))
                out[fn[:-9]] = img
    return out


def parse_tilemaps(scene):
    raw = open(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', scene + '.unity'),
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
    return layers


def board_bounds(data, layers):
    # maze walls + frame ring + 2 cells of plate margin on each side
    xs = [c[0] for c in data['walls']]
    ys = [c[1] for c in data['walls']]
    return min(xs) - 3, min(ys) - 3, max(xs) + 4, max(ys) + 4


def glow_blob(size, color, alpha, blur):
    g = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    c = color + (alpha,)
    d.ellipse([4, 4, size - 4, size - 4], fill=c)
    return g.filter(ImageFilter.GaussianBlur(blur))


def shot(scene):
    data = PICKED[scene]
    layers = parse_tilemaps(scene)
    x0, y0, x1, y1 = board_bounds(data, layers)
    tw, th = x1 - x0, y1 - y0

    # integer-ish tile scale that fits the page canvas with margins
    scale = min((CANVAS[0] - 88) / (tw * 16), (CANVAS[1] - 56) / (th * 16))
    scale = max(2.0, int(scale * 4) / 4.0)          # snap to 0.25 steps
    ts = int(16 * scale)                            # tile px on canvas

    board = Image.new('RGBA', (tw * ts, th * ts), BG)
    for nm in ('Background', 'Ground', 'Walls'):
        for (x, y), name in layers[nm].items():
            spr = SPRITES.get(name)
            if not spr:
                continue
            px = (x - x0) * ts
            py = (y1 - 1 - y) * ts
            board.alpha_composite(spr.resize((ts, ts), Image.NEAREST), (px, py))

    def w2p(wx, wy):
        return ((wx - x0) * ts, (y1 - wy) * ts)

    def ent(base):
        return Image.open(os.path.join(ENT, base)).convert('RGBA')

    # glows (fake bloom), then entities
    glows = Image.new('RGBA', board.size, (0, 0, 0, 0))
    gb = glows.load() if False else None
    def put_glow(wx, wy, color, radius, alpha=110, blur=None):
        px, py = w2p(wx, wy)
        r = int(radius * scale)
        blob = glow_blob(r * 2, color, alpha, blur if blur else max(3, int(r * 0.6)))
        glows.alpha_composite(blob, (int(px) - r, int(py) - r))
    for hz in data['hazards']:
        put_glow(hz[0] + 0.5, hz[1] + 0.5, (255, 60, 50), 13, 55)
    fx, fy = data['finish'][0] + 0.5, data['finish'][1] + 0.5
    put_glow(fx, fy, (40, 220, 130), 12, 50)
    sx, sy = data['start'][0] + 0.5, data['start'][1] + 0.5
    put_glow(sx, sy, (40, 190, 215), 17, 65)
    board.alpha_composite(glows)

    tsz = int(ts * 1.0)
    pimg = ent('Player_1.png').resize((tsz, tsz), Image.NEAREST)
    px, py = w2p(sx, sy)
    board.alpha_composite(pimg, (int(px) - tsz // 2, int(py) - tsz // 2))
    himg = ent('ShortCircuit_1.png').resize((tsz, tsz), Image.NEAREST)
    for hz in data['hazards']:
        px, py = w2p(hz[0] + 0.5, hz[1] + 0.5)
        board.alpha_composite(himg, (int(px) - tsz // 2, int(py) - tsz // 2))
    fimg = ent('Finish_2.png').resize((tsz, tsz), Image.NEAREST)
    px, py = w2p(fx, fy)
    board.alpha_composite(fimg, (int(px) - tsz // 2, int(py) - tsz // 2))

    canvas = Image.new('RGBA', CANVAS, BG)
    ox = (CANVAS[0] - board.width) // 2
    oy = (CANVAS[1] - board.height) // 2
    canvas.alpha_composite(board, (ox, oy))
    out = os.path.join(OUT, 'screenshot_%s.png' % scene)
    canvas.convert('RGB').save(out)
    print('saved', out, 'scale %.2f (%dpx/tile)' % (scale, ts))


SPRITES = load_tile_sprites()

if __name__ == '__main__':
    for s in ('Level_1_2', 'Level_2_3', 'Level_3_1', 'Level_3_3'):
        shot(s)
