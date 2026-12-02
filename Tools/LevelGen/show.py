"""Show levels as ASCII maps.

Usage:
    python show.py                      # all picked_*.json, side by side
    python show.py picked_easy.json     # one pick file
    python show.py ../../Assets/Scenes/Levels/Level_2_3.unity   # a real scene
"""
import glob
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from slide import load_level  # noqa: E402

LEGEND = 'S start, F finish, x ShortCircuit, # wall; top row = top of the board'


def grid(level):
    w, h = level['w'], level['h']
    g = [['.'] * w for _ in range(h)]
    for x, y in level['walls']:
        g[y][x] = '#'
    for x, y in level['hazards']:
        g[y][x] = 'x'
    sx, sy = level['start']
    g[sy][sx] = 'S'
    fx, fy = level['finish']
    g[fy][fx] = 'F'
    return [''.join(row) for row in reversed(g)]


def header(level):
    m = level['metrics']
    return '%s S%d dS%d one%d sep%d' % (level['scene'].replace('Level_', ''),
                                        m['S'], m.get('dS', 0), m.get('one', 0),
                                        m.get('sep', 0))


def side_by_side(levels):
    cols = [grid(c) for c in levels]
    heads = [header(c) for c in levels]
    widths = [max(len(h), max(len(r) for r in g)) for h, g in zip(heads, cols)]
    rows = ['   '.join(h.ljust(w) for h, w in zip(heads, widths))]
    for i in range(max(len(g) for g in cols)):
        rows.append('   '.join((g[i] if i < len(g) else '').ljust(w)
                               for g, w in zip(cols, widths)))
    return '\n'.join(rows)


def as_level(b):
    return dict(scene=os.path.basename(sys.argv[1]), w=b.w, h=b.h,
                walls=sorted(b.walls), start=b.start, finish=b.finish,
                hazards=sorted(b.hazards), metrics=b.analyze())


if __name__ == '__main__':
    print(LEGEND)
    print()
    args = sys.argv[1:]
    if args and args[0].endswith('.unity'):
        print(as_level(load_level(os.path.abspath(args[0])))['metrics'])
        print(load_level(os.path.abspath(args[0])).to_text())
        sys.exit(0)

    files = args or sorted(glob.glob(os.path.join(TOOLS, 'picked_*.json')))
    for f in files:
        levels = json.load(open(os.path.join(TOOLS, f) if not os.path.isabs(f) else f,
                                encoding='utf-8'))
        print(os.path.basename(f))
        print(side_by_side(levels))
        print()
