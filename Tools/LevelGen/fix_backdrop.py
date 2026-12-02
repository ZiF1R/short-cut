"""Decorate the level backdrop (the Background tilemap around the board).

Only the Background tilemap is touched -- Ground/Walls (the maze), prefab
positions and camera stay untouched. Decor replaces the flat path-ground
fill in a few cells around the board:

  * trace stubs: 2-4 cell copper lines running from the board frame outward,
    ending with a via or a gold pad (like the board is wired to the world)
  * a few standalone components (resistors / condensators / one chip)
    scattered in the margin
  * a couple of extra vias

Everything is deterministic per scene (md5 of the scene name) and fits
inside the camera-visible rect, so nothing is placed off-screen.

Usage:  python fix_backdrop.py [--dry]
"""
import hashlib
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_scenes as bs  # noqa: E402
from fix_walls import Vocab2  # noqa: E402

ROOT = bs.ROOT
LEVELS = bs.LEVELS

TRACE_H = 'decor_trace_h'
TRACE_V = 'decor_trace_v'
VIA = 'decor_via'
PAD = 'decor_pad'
SCATTER = ['decor_chip', 'decor_cap', 'decor_cap_small',
           'decor_res_v_blue', 'decor_res_v_red',
           'decor_res_h_blue', 'decor_res_h_red']

rng_of = lambda name: random.Random(int(hashlib.md5(name.encode()).hexdigest()[:8], 16))


def scene_name(path):
    return os.path.basename(path)[:-len('.unity')]


def split_docs(raw):
    return bs.split_docs(raw)


def camera_center(docs):
    """World position of the Main Camera prefab instance -> (cx, cy) cells."""
    tr = {}
    for d in docs:
        if d['cls'] in ('4', '224') and not d['stripped']:
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
            fa = re.search(r'm_Father: \{fileID: (-?\d+)\}', d['body'])
            p = re.search(r'm_LocalPosition: \{x: (-?[\d.eE+-]+), y: (-?[\d.eE+-]+)',
                          d['body'])
            tr[d['fid']] = [go, fa.group(1) if fa else '0',
                            (float(p.group(1)), float(p.group(2))) if p else (0.0, 0.0)]
    world = {}

    def wpos(f, guard=0):
        if f in world:
            return world[f]
        if f == '0' or f not in tr or guard > 32:
            return (0.0, 0.0)
        g, fa, p = tr[f]
        bx, by = wpos(fa, guard + 1)
        world[f] = (bx + p[0], by + p[1])
        return world[f]

    grid = (0.0, 0.0)
    name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                name[d['fid']] = m.group(1)
    for d in docs:
        if d['cls'] in ('4', '224') and not d['stripped']:
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
            if name.get(go) == 'Grid':
                grid = wpos(d['fid'])
                break

    for d in docs:
        if d['cls'] != '1001':
            continue
        if '049bf1cd2c9125b46a67f2803ec259c1' not in d['body']:
            continue
        props = dict(re.findall(r'propertyPath: ([\w.]+)\s*\n\s*value: (.*?)\s*\n', d['body']))
        if 'm_LocalPosition.x' not in props:
            continue
        par = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', d['body'])
        px, py = wpos(par.group(1)) if par else (0.0, 0.0)
        wx = px + float(props['m_LocalPosition.x'])
        wy = py + float(props['m_LocalPosition.y'])
        return (math.floor(wx - grid[0]), math.floor(wy - grid[1]))
    return None


def camera_ref(docs):
    for d in docs:
        if d['cls'] != '1001':
            continue
        if '049bf1cd2c9125b46a67f2803ec259c1' not in d['body']:
            continue
        rx = re.search(r'propertyPath: m_RefResolutionX\s*\n\s*value: (\d+)', d['body'])
        ry = re.search(r'propertyPath: m_RefResolutionY\s*\n\s*value: (\d+)', d['body'])
        return (int(rx.group(1)) if rx else 320, int(ry.group(1)) if ry else 200)
    return (320, 200)


def find_tilemap(doc_list, doc, go_name):
    return doc


def cells_of(body):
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


def visible_rect(walls_cells, ref, center):
    xs = [x for x, _ in walls_cells]
    ys = [y for _, y in walls_cells]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy = center
    vw, vh = ref[0] / 16.0, ref[1] / 16.0
    xmin, xmax = math.ceil(cx - vw / 2), math.floor(cx + vw / 2) - 1
    ymin, ymax = math.ceil(cy - vh / 2), math.floor(cy + vh / 2) - 1
    return (x0, y0, x1, y1), (xmin, ymin, xmax, ymax)


def decorate(scene, walls_cells, ref, center):
    """-> {(x, y): tile name} of decor cells (all outside the board frame)."""
    (x0, y0, x1, y1), (vx0, vy0, vx1, vy1) = visible_rect(walls_cells, ref, center)
    cx, cy = center
    rng = rng_of(scene)

    used = set(walls_cells)          # board + frame ring
    decor = {}

    def in_view(x, y):
        return vx0 <= x <= vx1 and vy0 <= y <= vy1

    def free(x, y):
        return in_view(x, y) and (x, y) not in used

    def far_from_decor(x, y, dist):
        return all(max(abs(x - p[0]), abs(y - p[1])) >= dist for p in decor)

    def side_cells(side, v, length):
        if side == 'E':
            return [(x1 + 1 + k, v) for k in range(length)]
        if side == 'W':
            return [(x0 - 1 - k, v) for k in range(length)]
        if side == 'N':
            return [(v, y1 + 1 + k) for k in range(length)]
        return [(v, y0 - 1 - k) for k in range(length)]   # S

    # ---- trace stubs from the frame edges ----
    for side in ('E', 'W', 'N', 'S'):
        horizontal = side in ('E', 'W')
        mid = int(cy if horizontal else cx)
        probe = side_cells(side, mid, 6)
        depth = 0
        while depth < len(probe) and free(*probe[depth]):
            depth += 1
        if depth < 2:
            continue
        length = min(rng.randint(2, 4), depth)

        lo, hi = (y0, y1) if horizontal else (x0, x1)
        cands = [v for v in range(lo, hi + 1)
                 if all(free(*p) for p in side_cells(side, v, length))]
        rng.shuffle(cands)
        picks = []
        for v in cands:
            if all(abs(v - p) >= 4 for p in picks):
                picks.append(v)
            if len(picks) >= rng.randint(1, 2):
                break
        for v in picks:
            cells = side_cells(side, v, length)
            if not all(far_from_decor(*p, 2) for p in cells):
                continue
            for k, p in enumerate(cells):
                decor[p] = (VIA if rng.random() < 0.7 else PAD) if k == length - 1 \
                    else (TRACE_H if horizontal else TRACE_V)
                used.add(p)

    # ---- scattered components in the margin ----
    def dist_to_ring(x, y):
        dx = max(x0 - x, x - x1, 0)
        dy = max(y0 - y, y - y1, 0)
        return max(dx, dy)

    margin = [(x, y) for x in range(vx0, vx1 + 1) for y in range(vy0, vy1 + 1)
              if (x, y) not in used and dist_to_ring(x, y) >= 2]
    rng.shuffle(margin)
    want = rng.randint(4, 7)
    placed = 0
    for c in margin:
        if placed >= want:
            break
        if far_from_decor(*c, 3):
            decor[c] = rng.choice(SCATTER)
            placed += 1
            used.add(c)

    # ---- a few loose vias ----
    for c in margin:
        if placed >= want + rng.randint(1, 2):
            break
        if c in used:
            continue
        if far_from_decor(*c, 3):
            decor[c] = VIA
            placed += 1
            used.add(c)

    return decor


def fix_scene(path, dry=False):
    scene = scene_name(path)
    raw = open(path, encoding='utf-8', errors='replace').read()
    head, docs = split_docs(raw)

    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])

    def find_tm(nm):
        for d in docs:
            if d['cls'] == '1839735485' and by_name.get(nm) == \
                    re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1):
                return d
        return None

    walls_doc, bg_doc = find_tm('Walls'), find_tm('Background')
    if walls_doc is None or bg_doc is None:
        raise ValueError(scene + ': missing tilemaps')

    walls_cells = set(cells_of(walls_doc['body']))
    ref = camera_ref(docs)
    center = camera_center(docs) or (0, 0)
    decor = decorate(scene, walls_cells, ref, center)

    ng = bs.name_guid()
    decor_guids = {ng[t] for t in
                   [TRACE_H, TRACE_V, VIA, PAD] + SCATTER}
    cells = cells_of(bg_doc['body'])
    # откат декора прошлых запусков к базовой заливке
    base_guid = ng['path-ground']
    restored = [c for c, g in cells.items() if g in decor_guids]
    for c in restored:
        cells[c] = base_guid
    replaced = 0
    for c, tname in decor.items():
        guid = ng[tname]
        if cells.get(c) != guid:
            replaced += 1
        cells[c] = guid
    print('%-12s decor %2d cells (restored %d, replaced %d) ref=%s center=%s' %
          (scene, len(decor), len(restored), replaced, ref, center))
    if dry:
        return

    vocab = Vocab2(bg_doc['body'])
    from collections import Counter
    cis = Counter(int(m.group(1)) for m in
                  re.finditer(r'm_TileColorIndex: (\d+)', bg_doc['body']))
    color_idx = cis.most_common(1)[0][0] if cis else 0
    if color_idx >= len(vocab.colors):
        color_idx = 0
    bg_doc['body'] = bs.rebuild_tilemap(bg_doc['body'], cells, vocab, color_idx)
    out = head + ''.join(d['hdr'] + '\n' + d['body'] for d in docs)
    open(path, 'w', encoding='utf-8', newline='\n').write(out)


def revert_scene(path):
    """Убрать весь декор с Background-тайлмапа, вернуть базовую заливку."""
    scene = scene_name(path)
    raw = open(path, encoding='utf-8', errors='replace').read()
    head, docs = split_docs(raw)

    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])

    bg_doc = None
    for d in docs:
        if d['cls'] == '1839735485' and by_name.get('Background') == \
                re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1):
            bg_doc = d
    if bg_doc is None:
        raise ValueError(scene + ': no Background tilemap')

    ng = bs.name_guid()
    decor_guids = {ng[t] for t in
                   [TRACE_H, TRACE_V, VIA, PAD] + SCATTER}
    cells = cells_of(bg_doc['body'])
    base_guid = ng['path-ground']
    restored = [c for c, g in cells.items() if g in decor_guids]
    for c in restored:
        cells[c] = base_guid
    print('%-12s reverted %d decor cells' % (scene, len(restored)))
    if not restored:
        return

    vocab = Vocab2(bg_doc['body'])
    from collections import Counter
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
    if '--revert' in sys.argv:
        for p in scenes:
            if not dry:
                revert_scene(p)
            else:
                print('(dry) would revert', scene_name(p))
        print('revert done')
        return
    for p in scenes:
        fix_scene(p, dry)
    print('done')


if __name__ == '__main__':
    main()
