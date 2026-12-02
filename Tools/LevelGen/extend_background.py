"""Extend the Background tilemap of level scenes so widescreen/fullscreen
aspect ratios never expose the camera's black clear color.

Adds `path-ground` cells around the existing background rect (the PCB board
and its copper frame keep their `pcb-bg` coverage untouched).

Usage:  python extend_background.py [--dry]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_scenes as bs  # noqa: E402  (Vocab2-like helpers, split_docs, rebuild_tilemap)

ROOT = bs.ROOT
LEVELS = bs.LEVELS
MARGIN_X = 12   # cells added to the left / right
MARGIN_Y = 6    # cells added to the top / bottom


class Vocab2(bs.Vocab):
    """Appends a missing sprite entry instead of raising."""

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


def cells_of(doc):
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


def extend_scene(scene_path, dry=False):
    scene = os.path.basename(scene_path)[:-len('.unity')]
    raw = open(scene_path, encoding='utf-8', errors='replace').read()
    head, docs = bs.split_docs(raw)

    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])

    bg_doc = walls_doc = None
    for d in docs:
        if d['cls'] != '1839735485':
            continue
        go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
        nm = next((n for n, f in by_name.items() if f == go), None)
        if nm == 'Background':
            bg_doc = d
        elif nm == 'Walls':
            walls_doc = d
    if bg_doc is None or walls_doc is None:
        raise ValueError(scene + ': missing Background/Walls tilemap')

    ng = bs.name_guid()
    cells = cells_of(bg_doc)
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    added = 0
    tiles = dict(cells)
    path_ground = ng['path-ground']
    for x in range(x0 - MARGIN_X, x1 + MARGIN_X + 1):
        for y in range(y0 - MARGIN_Y, y1 + MARGIN_Y + 1):
            if (x, y) in tiles:
                continue
            tiles[(x, y)] = path_ground
            added += 1

    print('%-12s rect %d cells -> %d cells (+%d)' % (scene, len(cells), len(tiles), added))
    if dry or not added:
        return added

    vocab = Vocab2(bg_doc['body'])
    from collections import Counter
    cis = Counter(int(m.group(1)) for m in
                  re.finditer(r'm_TileColorIndex: (\d+)', bg_doc['body']))
    color_idx = cis.most_common(1)[0][0] if cis else 0
    if color_idx >= len(vocab.colors):
        color_idx = 0
    bg_doc['body'] = bs.rebuild_tilemap(bg_doc['body'], tiles, vocab, color_idx)

    out = head + ''.join(d['hdr'] + '\n' + d['body'] for d in docs)
    open(scene_path, 'w', encoding='utf-8', newline='\n').write(out)
    return added


def main():
    dry = '--dry' in sys.argv
    total = 0
    for f in sorted(os.listdir(LEVELS)):
        if not f.endswith('.unity'):
            continue
        total += extend_scene(os.path.join(LEVELS, f), dry)
    print('total added cells:', total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
