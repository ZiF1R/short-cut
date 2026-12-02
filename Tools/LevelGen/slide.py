"""Slide-puzzle solver / metrics for EscapeFromLabyrinth levels.

Model (matches Player.cs / PlayerTrigger.cs / FinishTrigger.cs):
  * the player stands in a cell, one input = slide in one of 4 directions
  * the slide lasts while the next cell is free, the player stops in the
    last free cell of that line (grid centre -> wall = n + 0.5, floor)
  * Walls tilemap = solid cells; the board has a 1-cell solid frame
  * ShortCircuit = hazard, OnTriggerEnter2D -> crossing the cell = death,
    so a move whose path contains a hazard is illegal
  * Finish = trigger, pass-through: a move whose path contains the finish
    cell ends the level (the move counts as a solution)

World mapping (verified on Level_1_1):
  * Grid transform world position = (0, 0), tile anchor (0.5, 0.5)
  * cell (x, y) centre = (x + 0.5, y + 0.5) -> cell = floor(world)
"""
import re
import math
import collections

DIRS = [(0, 1), (0, -1), (-1, 0), (1, 0)]
OPP = {(0, 1): (0, -1), (0, -1): (0, 1), (-1, 0): (1, 0), (1, 0): (-1, 0)}


class Board:
    def __init__(self, w, h, walls=(), start=(0, 0), finish=None, hazards=()):
        self.w, self.h = w, h
        self.walls = set(walls)
        self.start = start
        self.finish = finish
        self.hazards = set(hazards)

    # ---------------- geometry ----------------
    def inside(self, c):
        return 0 <= c[0] < self.w and 0 <= c[1] < self.h

    def free(self, c):
        return self.inside(c) and c not in self.walls

    def slide(self, cell, d):
        """Cells crossed after `cell` (including the stop cell); None if blocked."""
        x, y = cell
        path = []
        while True:
            nx, ny = x + d[0], y + d[1]
            if not self.free((nx, ny)):
                break
            x, y = nx, ny
            path.append((x, y))
        return path or None

    def moves(self, cell, hazards=None):
        hazards = self.hazards if hazards is None else hazards
        out = []
        for d in DIRS:
            p = self.slide(cell, d)
            if not p:
                continue
            if any(c in hazards for c in p):
                continue
            out.append((d, p))
        return out

    # ---------------- solving ----------------
    def solve(self, hazards=None, finish=None, max_dist=200):
        hazards = self.hazards if hazards is None else hazards
        finish = self.finish if finish is None else finish

        dist = {self.start: 0}
        ways = {self.start: 1}
        first = {self.start: None}          # (prev cell, dir) of one shortest path
        q = collections.deque([self.start])
        sols = []                            # (len, prev cell, dir, stop cell)
        while q:
            c = q.popleft()
            d0 = dist[c]
            for d, p in self.moves(c, hazards):
                if finish is not None and finish in p:
                    sols.append((d0 + 1, c, d, p[-1]))
                    continue
                stop = p[-1]
                if stop not in dist:
                    dist[stop] = d0 + 1
                    ways[stop] = ways[c]
                    first[stop] = (c, d)
                    q.append(stop)
                elif dist[stop] == d0 + 1:
                    ways[stop] += ways[c]

        if not sols:
            return dict(dist=dist, S=None, nsol=0, path=None, dirs=None)
        S = min(s[0] for s in sols)
        nsol = sum(ways[s[1]] for s in sols if s[0] == S)
        ln, prev, d, stop = next(s for s in sols if s[0] == S)
        chain, dirs = [], []
        c = prev
        while True:
            chain.append(c)
            back = first[c]
            if back is None:
                break
            c = back[0]
        chain.reverse()
        # directions of the used path
        for a, b in zip(chain, chain[1:]):
            dirs.append(step_dir(a, b))
        dirs.append(d)
        chain.append(stop)
        return dict(dist=dist, S=S, nsol=nsol, path=chain, dirs=dirs)

    # ---------------- metrics ----------------
    def analyze(self):
        r = self.solve()
        out = dict(S=r['S'], nsol=r['nsol'])
        dist = r['dist']
        free = sum(1 for y in range(self.h) for x in range(self.w) if self.free((x, y)))
        out['cov'] = round(len(dist) / free, 2) if free else 0.0
        out['reach'] = len(dist)
        out['obst'] = len(self.walls)
        out['hz'] = len(self.hazards)
        if r['S'] is None:
            out.update(branch=0, revs=0, hz_hit=0, score=0.0)
            return out

        path, dirs = r['path'], r['dirs']
        branch = 0
        for i in range(len(dirs)):
            c = path[i]
            back = OPP[dirs[i - 1]] if i > 0 else None
            opts = 0
            for d, p in self.moves(c):
                if d == back:
                    continue
                # a move that hits the finish is still a real option
                opts += 1
            branch += max(0, opts - 1)
        revs = sum(1 for a, b in zip(dirs, dirs[1:]) if b == OPP[a])

        # hazards on the naive (hazard-free) optimal solution
        naive = self.solve(hazards=set())
        hit = set()
        if naive['path']:
            for i, d in enumerate(naive['dirs']):
                p = self.slide(naive['path'][i], d) or []
                hit |= {c for c in p if c in self.hazards}
        out.update(branch=branch, revs=revs, hz_hit=len(hit))
        return out

    # ---------------- io ----------------
    def to_text(self):
        rows = []
        for y in range(self.h - 1, -1, -1):
            row = ''
            for x in range(self.w):
                c = (x, y)
                if c in self.walls:
                    ch = '#'
                elif c == self.start:
                    ch = 'S'
                elif c == self.finish:
                    ch = 'F'
                elif c in self.hazards:
                    ch = 'x'
                else:
                    ch = '.'
                row += ch
            rows.append(row)
        return '\n'.join(rows)


def step_dir(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx:
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)


# ---------------------------------------------------------------- scene import
def load_level(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    blocks = re.split(r'(?m)^--- !u!(\d+) &(-?\d+)[ \t]*\r?\n', raw)
    docs = {}
    for i in range(1, len(blocks), 3):
        docs[blocks[i + 1]] = (blocks[i], blocks[i + 2])

    name, go_tr, tr = {}, {}, {}
    for f, (c, b) in docs.items():
        if c == '1':
            m = re.search(r'^  m_Name: (.*)$', b, re.M)
            name[f] = m.group(1) if m else '?'
        if c in ('4', '224'):
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b).group(1)
            fa = re.search(r'm_Father: \{fileID: (-?\d+)\}', b)
            p = re.search(r'm_LocalPosition: \{x: (-?[\d.eE+-]+), y: (-?[\d.eE+-]+)', b)
            tr[f] = [go, fa.group(1) if fa else '0',
                     (float(p.group(1)), float(p.group(2))) if p else (0.0, 0.0)]
            go_tr[go] = f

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

    tiles, grid_origin = {}, (0.0, 0.0)
    for f, (c, b) in docs.items():
        if c == '1839735485':
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b).group(1)
            tiles[name.get(go)] = set((int(x), int(y)) for x, y, z in
                                      re.findall(r'- first: \{x: (-?\d+), y: (-?\d+), z: (-?\d+)\}', b))
        if c in ('4', '224'):
            g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b)
            if g and name.get(g.group(1)) == 'Grid':
                grid_origin = wpos(f)

    def cell(wx, wy):
        return (math.floor(wx - grid_origin[0]), math.floor(wy - grid_origin[1]))

    start = finish = None
    hazards = set()
    for f, (c, b) in docs.items():
        if c != '1001':
            continue
        props = dict(re.findall(r'propertyPath: ([\w.]+)\s*\n\s*value: (.*?)\s*\n', b))
        if 'm_LocalPosition.x' not in props:
            continue
        par = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', b)
        px, py = wpos(par.group(1)) if par else (0.0, 0.0)
        wx = px + float(props['m_LocalPosition.x'])
        wy = py + float(props['m_LocalPosition.y'])
        cc = cell(wx, wy)
        nm = props.get('m_Name', '')
        if nm == 'Player':
            start = cc
        elif nm == 'Finish':
            finish = cc
        elif nm.startswith('ShortCircuit'):
            hazards.add(cc)

    ground, walls = tiles.get('Ground', set()), tiles.get('Walls', set())
    xs = [x for x, y in ground | walls]
    ys = [y for x, y in ground | walls]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0 - 1, y1 - y0 - 1
    nw = set((x - x0 - 1, y - y0 - 1) for x, y in walls if x0 < x < x1 and y0 < y < y1)
    ns = (start[0] - x0 - 1, start[1] - y0 - 1)
    nf = (finish[0] - x0 - 1, finish[1] - y0 - 1)
    nh = set((x - x0 - 1, y - y0 - 1) for x, y in hazards)
    return Board(w, h, nw, ns, nf, nh)


if __name__ == '__main__':
    b = load_level(r'D:\Documents\Gamedev\Projects\EscapeFromLabyrinth\Assets\Scenes\Levels\Level_1_1.unity')
    print('interior %dx%d  walls %d  start %s  finish %s  hazards %s'
          % (b.w, b.h, len(b.walls), b.start, b.finish, sorted(b.hazards)))
    print(b.to_text())
    print(b.analyze())
