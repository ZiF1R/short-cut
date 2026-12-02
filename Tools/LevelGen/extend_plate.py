"""Widen the PCB plate margin around the maze in every level scene.

The Background tilemap's pcb-bg patch currently ends right at the wall
frame ring, which makes the plate look cropped. This adds two more cells
of plate on every side (only replacing the plain path-ground fill, so
backdrop decor is preserved) and rebuilds the Background tilemap.

Usage:  python extend_plate.py [--dry]
"""
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_scenes as bs  # noqa: E402
from fix_walls import Vocab2  # noqa: E402

LEVELS = bs.LEVELS


def cells_of(body):
    """(x, y) -> tile asset guid for a Tilemap block."""
    assets = [m.group(2) for m in re.finditer(
        r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 2\}', body)]
    cells = {}
    for m in re.finditer(
            r'first: \{x: (-?\d+), y: (-?\d+), z: 0\}\s*\n\s*second:\s*\n'
            r'\s*serializedVersion: 2\s*\n\s*m_TileIndex: (\d+)', body):
        ai = int(m.group(3))
        cells[(int(m.group(1)), int(m.group(2)))] = \
            assets[ai] if ai < len(assets) else None
    return cells


def find_tm(docs, by_name, nm):
    for d in docs:
        if d['cls'] == '1839735485' and by_name.get(nm) == \
                re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1):
            return d
    return None


def fix_scene(path, dry=False):
    scene = os.path.basename(path)[:-6]
    raw = open(path, encoding='utf-8', errors='replace').read()
    head, docs = bs.split_docs(raw)
    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])
    walls_doc, bg_doc = find_tm(docs, by_name, 'Walls'), find_tm(docs, by_name, 'Background')
    if walls_doc is None or bg_doc is None:
        print(scene, ': missing tilemaps')
        return

    ring = cells_of(walls_doc['body'])
    xs = [x for x, _ in ring]
    ys = [y for _, y in ring]
    rx0, rx1, ry0, ry1 = min(xs), max(xs), min(ys), max(ys)

    ng = bs.name_guid()
    pcb = ng['pcb-bg']
    ground = ng['path-ground']
    cells = cells_of(bg_doc['body'])

    added = 0
    for x in range(rx0 - 2, rx1 + 3):
        for y in range(ry0 - 2, ry1 + 3):
            cur = cells.get((x, y))
            if cur == pcb:
                continue
            if cur is None or cur == ground:      # keep decor / anything else
                cells[(x, y)] = pcb
                added += 1
    print('%-12s plate ring %d..%d x %d..%d, +%d pcb cells' %
          (scene, rx0 - 2, rx1 + 2, ry0 - 2, ry1 + 2, added))
    if dry or not added:
        return

    vocab = Vocab2(bg_doc['body'])
    cis = Counter(int(m.group(1)) for m in
                  re.finditer(r'm_TileColorIndex: (\d+)', bg_doc['body']))
    color_idx = cis.most_common(1)[0][0] if cis else 0
    if color_idx >= len(vocab.colors):
        color_idx = 0
    bg_doc['body'] = bs.rebuild_tilemap(bg_doc['body'], cells, vocab, color_idx)
    out = head + ''.join(d['hdr'] + '\n' + d['body'] for d in docs)
    open(path, 'w', encoding='utf-8', newline='\n').write(out)


def main():
    dry = '--dry' in sys.argv
    scenes = sorted(os.path.join(LEVELS, f) for f in os.listdir(LEVELS)
                    if f.endswith('.unity'))
    for p in scenes:
        fix_scene(p, dry)
    print('done' + (' (dry)' if dry else ''))


if __name__ == '__main__':
    main()
