"""Fix wall tile art on generated levels (Level_1_2 ... Level_3_3).

The maze itself (wall cells, start/finish/hazards) is untouched -- only the
tile asset assigned to each interior wall cell of the Walls tilemap changes.

Rules (all tiles exist in Assets/_Game/GameAssets/Sprites/Tiles):
  * junctions (E/W and N/S connect): chip corner / T tiles, chip-body for the
    cross -- pins always face the free cell, body continues into walls
  * horizontal runs: chip-left + chip-middle* + chip-right (pins along the
    whole run, caps at the ends)
  * vertical runs (no E/W branches): split into self-complete pieces so no
    leads dangle:
      - 2-cell pieces: a full small resistor (top+bottom caps, one color per
        pair) or a 2-cell vertical chip (chip-top + chip-bottom)
      - 1-cell pieces: standalone components (vertical resistor singles,
        condensators, chip-single)
  * isolated cells (no wall neighbours): standalone components, choice is
    deterministic (md5 of scene+coords)

Usage:  python fix_walls.py [--dry]
"""
import os
import re
import sys
import hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_scenes as bs  # noqa: E402  (Vocab, split_docs, rebuild_tilemap, name_guid)

ROOT = bs.ROOT
LEVELS = bs.LEVELS
SKIP = {'Level_1_1'}          # hand-made reference level stays untouched


class Vocab2(bs.Vocab):
    """Like build_scenes.Vocab, but appends a missing sprite entry instead of
    raising -- some scenes have tile assets in m_TileAssetArray whose sprite
    never made it into m_TileSpriteArray (leftovers from the template)."""

    def sprite_index(self, asset_guid):
        ai = self.by_guid[asset_guid]
        if ai in self.a2s:
            return self.a2s[ai]
        path = bs.guid_path()[asset_guid]
        t = open(path, encoding='utf-8', errors='replace').read()
        m = re.search(r'm_Sprite: \{fileID: (-?\d+), guid: (\w+), type: 3\}', t)
        if not m:
            raise ValueError('tile %s has no sprite' % path)
        key = (m.group(1), m.group(2))
        for i, sp in enumerate(self.sprites):
            if sp == key:
                return i
        self.sprites.append(key)
        return len(self.sprites) - 1



ISOLATED = [
    'chip-single',
    'condensator-single',
    'condensator-small-single',
    'condensator-small-black-single',
    'resistor-small-single-vertical-blue',
    'resistor-small-single-vertical-red',
    'resistor-small-single-horizontal-blue',
    'resistor-small-single-horizontal-red',
]

# standalone pieces placed inside vertical runs (must not touch cell edges)
STANDALONE_V = [
    'resistor-small-single-vertical-blue',
    'resistor-small-single-vertical-red',
    'condensator-single',
    'condensator-small-single',
    'condensator-small-black-single',
    'chip-single',
]


def hbits(scene, x, y, salt):
    """Deterministic pseudo-random bits per cell."""
    h = hashlib.md5(('%s:%d:%d:%s' % (scene, x, y, salt)).encode()).digest()
    return h[0]


def pick_isolated(scene, x, y):
    return ISOLATED[hbits(scene, x, y, 'iso') % len(ISOLATED)]


def pick_color(scene, x, y):
    return 'red' if hbits(scene, x, y, 'col') & 1 else 'blue'


def new_wall_tiles(scene, walls_cells):
    """walls_cells: set of (x, y) interior wall cells -> {(x, y): tile name}."""

    def conns(x, y):
        return ((x, y + 1) in walls_cells, (x, y - 1) in walls_cells,
                (x + 1, y) in walls_cells, (x - 1, y) in walls_cells)  # N S E W

    def pure_vert(x, y):
        n, s, e, w = conns(x, y)
        return not e and not w

    out = {}

    # ---- vertical segments: split into self-complete pieces ----
    vcells = {(x, y) for (x, y) in walls_cells if pure_vert(x, y)}
    seen = set()
    for (x, y) in sorted(vcells, key=lambda p: (p[0], -p[1])):
        if (x, y) in seen:
            continue
        top = y
        while (x, top + 1) in vcells:
            top += 1
        bot = y
        while (x, bot - 1) in vcells:
            bot -= 1
        seg = [(x, yy) for yy in range(top, bot - 1, -1)]   # top -> bottom
        seen.update(seg)
        L = len(seg)
        i = 0
        if L % 2 == 1 and hbits(scene, x, bot, 'seg') & 1:
            out[seg[0]] = STANDALONE_V[hbits(scene, x, seg[0][1], 'sv') % len(STANDALONE_V)]
            i = 1
        while i < L:
            if i + 1 < L:
                ct, cb = seg[i], seg[i + 1]                 # chunk top / bottom
                outer_free = ((x, ct[1] + 1) not in walls_cells and
                              (x, cb[1] - 1) not in walls_cells)
                if outer_free and hbits(scene, x, ct[1], 'chunk') & 1:
                    out[ct], out[cb] = 'chip-top', 'chip-bottom'
                else:
                    c = pick_color(scene, x, ct[1])         # one color per pair
                    out[ct] = 'resistor-small-top-' + c
                    out[cb] = 'resistor-small-bottom-' + c
                i += 2
            else:
                out[seg[i]] = STANDALONE_V[hbits(scene, x, seg[i][1], 'sv') % len(STANDALONE_V)]
                i += 1

    # ---- everything else ----
    for (x, y) in walls_cells:
        if (x, y) in out:
            continue
        n, s, e, w = conns(x, y)
        if e or w:
            if n or s:
                # junctions: pins face the free side, body continues into walls
                if e and w and n and s:
                    name = 'chip-body'                       # cross
                elif e and w and n:
                    name = 'chip-bottom-corner'              # T opening south
                elif e and w and s:
                    name = 'chip-top-corner'                 # T opening north
                elif n and s and e:
                    name = 'chip-left-corner'                # T opening west
                elif n and s and w:
                    name = 'chip-right-corner'               # T opening east
                elif e and s:
                    name = 'chip-top-left-corner'            # continues S+E
                elif e and n:
                    name = 'chip-bottom-left-corner'         # continues N+E
                elif w and s:
                    name = 'chip-top-right-corner'           # continues S+W
                else:
                    name = 'chip-bottom-right-corner'        # continues N+W
            else:
                # pure horizontal
                if e and w:
                    name = 'chip-middle'
                elif e:
                    name = 'chip-left'
                else:
                    name = 'chip-right'
        else:
            # vertical leftovers (N/S neighbour is a junction) or isolated
            name = STANDALONE_V[hbits(scene, x, y, 'sv') % len(STANDALONE_V)] \
                if (n or s) else \
                ISOLATED[hbits(scene, x, y, 'iso') % len(ISOLATED)]
        out[(x, y)] = name
    return out


def cells_of(doc, vocab):
    """{(x, y): asset guid} for one Tilemap doc."""
    assets = [m.group(2) for m in re.finditer(
        r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 2\}', doc['body'])]
    cells = {}
    for m in re.finditer(
            r'first: \{x: (-?\d+), y: (-?\d+), z: 0\}\s*\n\s*second:\s*\n'
            r'\s*serializedVersion: 2\s*\n\s*m_TileIndex: (\d+)', doc['body']):
        ai = int(m.group(3))
        cells[(int(m.group(1)), int(m.group(2)))] = \
            assets[ai] if ai < len(assets) else None
    return cells


def fix_scene(scene_path, dry=False):
    scene = os.path.basename(scene_path)[:-len('.unity')]
    raw = open(scene_path, encoding='utf-8', errors='replace').read()
    head, docs = bs.split_docs(raw)

    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])

    walls_doc = None
    for d in docs:
        if d['cls'] == '1839735485' and by_name.get('Walls') == \
                re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1):
            walls_doc = d
    if walls_doc is None:
        raise ValueError(scene + ': no Walls tilemap')

    ng = bs.name_guid()
    cells = cells_of(walls_doc, None)
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    interior = {c for c in cells if x0 < c[0] < x1 and y0 < c[1] < y1}

    named = new_wall_tiles(scene, interior)
    changed = 0
    tiles = {}
    for c, guid in cells.items():
        if c in interior:
            new = ng[named[c]]
            if guid != new:
                changed += 1
            tiles[c] = new
        else:
            if guid is None:
                raise ValueError('%s: ring cell %s has no asset' % (scene, c))
            tiles[c] = guid

    print('%-12s interior %2d cells, changed %2d' % (scene, len(interior), changed))
    if dry:
        return changed

    vocab = Vocab2(walls_doc['body'])

    # pick the tile-color index actually used by existing cells (Unity may have
    # pruned the template's 2-entry color array down to 1 on save)
    from collections import Counter
    cis = Counter(int(m.group(1)) for m in
                  re.finditer(r'm_TileColorIndex: (\d+)', walls_doc['body']))
    color_idx = cis.most_common(1)[0][0] if cis else 0
    if color_idx >= len(vocab.colors):
        color_idx = 0
    walls_doc['body'] = bs.rebuild_tilemap(walls_doc['body'], tiles, vocab, color_idx)
    out = head + ''.join(d['hdr'] + '\n' + d['body'] for d in docs)
    open(scene_path, 'w', encoding='utf-8', newline='\n').write(out)
    return changed


def main():
    dry = '--dry' in sys.argv
    scenes = sorted(f for f in os.listdir(LEVELS)
                    if f.endswith('.unity') and os.path.basename(f)[:-len('.unity')] not in SKIP)
    total = 0
    for f in scenes:
        total += fix_scene(os.path.join(LEVELS, f), dry)
    print('total changed cells:', total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
