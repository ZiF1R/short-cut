"""Level generator for EscapeFromLabyrinth (offline candidate pool).

Design notes
------------
* board = interior field (7x7 / 10x10 / 13x13) + 1-cell solid frame
* the player slides to the last free cell of a line (walls stop it)
* ShortCircuit cell = forbidden (crossing it = death); Finish cell = solution
* generator = pillar room -> pick start -> pick finish by S band ->
  add hazards (detours + traps + finish guards, spread out) -> metrics

Difficulty (per-level cfg)
--------------------------
Smin/Smax   final number of slides in the optimal route
Bmin/Bmax   base S before hazards (hazards must raise it by min_dS slides)
min_revs    reversals that EVERY shortest route has to make (path is not a
            straight "read it and go" line)
min_dS      how many extra slides the hazards have to force
max_one     how many stops may finish the level in one move (obviousness)
min_sep     min Chebyshev distance between two ShortCircuits (spread)
stuck       reachable stops from which the finish is no longer reachable
            (must be 0: the player may never soft-lock)

Usage:
    python generate.py easy 16 99    # 16 candidates -> pool_easy.json
"""
import collections
import heapq
import json
import os
import random
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from slide import Board, DIRS, OPP

STATS = collections.Counter()


# ----------------------------------------------------------------- helpers
def cells_of(w, h):
    return [(x, y) for y in range(h) for x in range(w)]


SHAPES = [(1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3), (4, 1), (1, 4),
          (5, 1), (1, 5)]
WEIGHTS = [6, 5, 5, 2, 4, 4, 3, 3, 2, 2]


def _has_2x2(walls):
    for a, b in walls:
        if (a + 1, b) in walls and (a, b + 1) in walls and (a + 1, b + 1) in walls:
            return True
    return False


def _connected(w, h, walls):
    total = w * h - len(walls)
    if total <= 0:
        return False
    start = next((x, y) for y in range(h) for x in range(w)
                 if (x, y) not in walls)
    seen = {start}
    q = [start]
    while q:
        x, y = q.pop()
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in walls \
                    and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    return len(seen) == total


def gen_walls(w, h, density, rng):
    """Pillars/corridors. A block is only accepted if the free area stays
    connected, so we can go denser than the old pure-random version."""
    target = max(1, int(round(w * h * density)))
    walls = set()
    for _ in range(400):
        if len(walls) >= target:
            break
        kind = rng.choices(SHAPES, weights=WEIGHTS)[0]
        bw, bh = kind
        x, y = rng.randrange(w), rng.randrange(h)
        blk = {(x + i, y + j) for i in range(bw) for j in range(bh)}
        if any(not (0 <= a < w and 0 <= b < h) for a, b in blk):
            continue
        if blk & walls:
            continue
        new = walls | blk
        if len(new) > target + 4 or _has_2x2(new):
            continue
        # an isolated block can never split the free area -> skip the flood
        touches = any((a + dx, b + dy) in walls
                      or not (0 <= a + dx < w and 0 <= b + dy < h)
                      for a, b in blk
                      for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        if touches and not _connected(w, h, new):
            continue
        walls = new
    return walls


def flood(b, blocked):
    seen = {b.start}
    q = [b.start]
    while q:
        x, y = q.pop()
        for d in DIRS:
            n = (x + d[0], y + d[1])
            if b.free(n) and n not in blocked and n not in seen:
                seen.add(n)
                q.append(n)
    return seen


def bfs(b, blocked=frozenset()):
    dist = {b.start: 0}
    ways = {b.start: 1}
    first = {b.start: None}
    q = [b.start]
    order = [b.start]
    while q:
        c = q.pop(0)
        for d in DIRS:
            p = b.slide(c, d)
            if not p or any(x in blocked for x in p):
                continue
            stop = p[-1]
            if stop not in dist:
                dist[stop] = dist[c] + 1
                ways[stop] = ways[c]
                first[stop] = (c, d)
                q.append(stop)
                order.append(stop)
            elif dist[stop] == dist[c] + 1:
                ways[stop] += ways[c]
    return dist, ways, first, order


def finish_stats(b, blocked=frozenset()):
    """finish cell -> (S, nsol, one) where one = stops that win in 1 move."""
    dist, ways, first, order = bfs(b, blocked)
    out, cnt = {}, {}
    for c in order:
        for d in DIRS:
            p = b.slide(c, d)
            if not p or any(x in blocked for x in p):
                continue
            for f in p:
                if f == b.start:
                    continue
                cand = (dist[c] + 1, ways[c])
                if f not in out or cand < out[f]:
                    out[f] = cand
                cnt[f] = cnt.get(f, 0) + 1
    return {f: (s, n, cnt[f]) for f, (s, n) in out.items()}


def first_lines(b):
    """Cells crossed by the four opening slides from the start (must stay safe)."""
    out = set()
    for d in DIRS:
        out |= set(b.slide(b.start, d) or [])
    return out


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def min_reversals(b, finish, hazards, S):
    """Reversals of the *least twisty* shortest route (0 if none found)."""
    INF = 10 ** 9
    best = {(b.start, None): (0, 0)}
    pq = [(0, 0, 0, b.start, None)]
    win, tick = None, 0
    while pq:
        d, r, _, c, ld = heapq.heappop(pq)
        if best.get((c, ld)) != (d, r):
            continue
        for dd, p in b.moves(c, hazards):
            nd = d + 1
            nr = r + (1 if ld is not None and dd == OPP[ld] else 0)
            if finish in p:
                if nd == S:
                    win = nr if win is None else min(win, nr)
                continue
            if nd >= S:
                continue
            stop = p[-1]
            key = (stop, dd)
            if (nd, nr) < best.get(key, (INF, INF)):
                best[key] = (nd, nr)
                tick += 1
                heapq.heappush(pq, (nd, nr, tick, stop, dd))
    return win if win is not None else 0


def solve_info(b, finish, hazards):
    """solve() + reachable set + stuck count (stops that can no longer win)."""
    r = b.solve(hazards=hazards, finish=finish)
    reach = set(r['dist'])
    back = {}
    win = set()
    for c in reach:
        for d, p in b.moves(c, hazards):
            if finish in p:
                win.add(c)
                continue
            back.setdefault(p[-1], set()).add(c)
    good = set(win)
    q = list(win)
    while q:
        stop = q.pop()
        for c in back.get(stop, ()):
            if c not in good:
                good.add(c)
                q.append(c)
    r['reach'] = reach
    r['stuck'] = len(reach - good)
    r['one'] = len(win)
    return r


# ----------------------------------------------------------------- scoring
def measure(b, finish, hazards):
    r = solve_info(b, finish, hazards)
    if r['S'] is None:
        return None
    path, dirs = r['path'], r['dirs']
    order = list(r['dist'])
    branch = 0
    for i in range(len(dirs)):
        back = OPP[dirs[i - 1]] if i > 0 else None
        opts = sum(1 for d, p in b.moves(path[i], hazards) if d != back)
        branch += max(0, opts - 1)
    turns = sum(1 for a, c in zip(dirs, dirs[1:]) if c != a)
    revs = min_reversals(b, finish, hazards, r['S'])
    xs = [p[0] for p in path]
    ys = [p[1] for p in path]
    spread = round(((max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)) / (b.w * b.h), 2)
    tot = n = 0
    for c in order:
        for d, p in b.moves(c, hazards):
            tot += len(p)
            n += 1
    avg_slide = round(tot / n, 2) if n else 0.0
    # hazards forcing a detour = crossed by the hazard-free optimal line
    naive = b.solve(hazards=set(), finish=finish)
    detour = set()
    if naive['path']:
        for i, d in enumerate(naive['dirs']):
            p = b.slide(naive['path'][i], d) or []
            detour |= {c for c in p if c in hazards}
    # traps = hazards crossed by an alternative move from a solution stop
    trap = set()
    for i in range(len(dirs)):
        back = OPP[dirs[i - 1]] if i > 0 else None
        for d, p in b.moves(path[i], set()):
            if d == back or d == dirs[i]:
                continue
            trap |= {c for c in p if c in hazards}
    # shortest distance between two hazards (Chebyshev) + board coverage
    hs = sorted(hazards)
    sep = min((cheb(a, c) for i, a in enumerate(hs) for c in hs[i + 1:]), default=99)
    if hs:
        hx = [c[0] for c in hs]
        hy = [c[1] for c in hs]
        hzbox = round(((max(hx) - min(hx) + 1) * (max(hy) - min(hy) + 1))
                      / (b.w * b.h), 2)
    else:
        hzbox = 0.0
    m = dict(S=r['S'], nsol=r['nsol'], branch=branch, revs=revs, turns=turns,
             spread=spread, avg_slide=avg_slide, reach=len(r['reach']),
             cov=round(len(r['reach']) / (b.w * b.h - len(b.walls)), 2),
             hz=len(hazards), detour=len(detour), trap=len(trap),
             sep=sep, hzbox=hzbox, one=r['one'], stuck=r['stuck'],
             S0=naive['S'], dS=(r['S'] - naive['S']) if naive['S'] else 0)
    return m


def quality(m, cfg):
    if not m:
        return -1e9
    s = 0.0
    s -= abs(m['S'] - cfg.get('Starget', (cfg['Smin'] + cfg['Smax']) / 2)) * 1.2
    s += min(m['branch'], 16) * 0.7
    s += 3.0 if m['nsol'] == 1 else -3.0 * (m['nsol'] - 1)
    s += min(m['turns'], 12) * 0.25
    s += m['spread'] * 2.0
    s += min(m['detour'], 4) * 1.3 + min(m['trap'], 5) * 0.7
    s += min(m['dS'], 3) * 1.2
    s += (m['sep'] if m['sep'] < 90 else 4) * 0.4
    s += m.get('hzbox', 0.0) * 2.0
    s -= max(0, m['one'] - 1) * 1.2
    s -= m['stuck'] * 5.0
    s += max(0.0, min(m['avg_slide'], 4.0) - 1.0) * 0.4
    if m['cov'] < cfg.get('min_cov', 0.3):
        s -= 2.0
    return s


# ----------------------------------------------------------------- hazards
def place_hazards(b, finish, cfg, rng):
    opening = first_lines(b)
    sep = cfg.get('min_sep', 3)
    smin, smax = cfg['Smin'], cfg['Smax']
    max_hz = cfg.get('max_hz', 99)
    hz = set()
    cur = b.solve(hazards=hz, finish=finish)
    if cur['S'] is None or cur['S'] > smax:
        STATS['hz:baseS'] += 1
        return None

    def ok(c):
        return (c not in hz and c not in opening and c != finish and c != b.start
                and all(cheb(c, h) >= sep for h in hz))

    def accept_off(c):
        """Hazard off every shortest route: S and nsol cannot change."""
        if len(hz) >= max_hz:
            return False
        if ok(c):
            hz.add(c)
            return True
        return False

    def try_detour(c):
        """Hazard on the current optimal route: solve to see the new S."""
        nonlocal cur
        if len(hz) >= max_hz:
            return False
        if not ok(c):
            return False
        r = b.solve(hazards=hz | {c}, finish=finish)
        if r['S'] is None or r['S'] > smax or r['S'] < cur['S']:
            return False
        hz.add(c)
        cur = r
        return True

    def sol_cells():
        out = set()
        for i, d in enumerate(cur['dirs']):
            out |= set(b.slide(cur['path'][i], d) or [])
        return out

    def sol_stops():
        return set(cur['path'])

    # 1) detours: hazards on the current optimal line -> route must change
    S0 = cur['S']
    need_dS = cfg.get('min_dS', 0)
    guard = 0
    while (cur['S'] < smin or cur['S'] - S0 < need_dS) and guard < 10:
        guard += 1
        cand = []
        for i, d in enumerate(cur['dirs']):
            for j, c in enumerate(b.slide(cur['path'][i], d) or []):
                if c in (finish, b.start) or c in hz:
                    continue
                cand.append((j, c))
        rng.shuffle(cand)
        cand.sort(key=lambda t: -t[0])       # deepest cells first
        added = False
        for _, c in cand[:18]:
            if try_detour(c):
                added = True
                break
        if not added:
            break

    # 2) traps: tempting alternative moves from the solution stops
    need = cfg.get('min_trap', 0)
    if need > 0:
        pairs = []
        path, dirs = cur['path'], cur['dirs']
        blocked_now = sol_cells()
        for i in range(len(dirs)):
            back = OPP[dirs[i - 1]] if i > 0 else None
            for d, p in b.moves(path[i], set()):
                if d == back or d == dirs[i]:
                    continue
                for j, c in enumerate(p):
                    if c in (finish, b.start) or c in blocked_now or c in hz:
                        continue
                    pairs.append((len(b.moves(path[i], set())), j, c, rng.random()))
        while need > 0 and pairs:
            pairs.sort(key=lambda t: (
                -min((cheb(t[2], h) for h in hz), default=99),
                -t[0], -t[1], t[3]))
            placed = False
            for k, (_, _, c, _) in enumerate(pairs):
                if accept_off(c):
                    pairs.pop(k)
                    need -= 1
                    placed = True
                    break
            if not placed:
                break

    # 3) guard the finish: kill off some one-move approaches (obviousness)
    limit_one = cfg.get('max_one', 99)
    if sum(1 for c in cur['dist']
           if any(finish in p for _, p in b.moves(c, hz))) > limit_one:
        sol = sol_cells()
        pairs = []
        for c in cur['dist']:
            for d, p in b.moves(c, hz):
                if finish not in p:
                    continue
                for j, x in enumerate(p):
                    if x in (finish, b.start) or x in sol or x in hz:
                        continue
                    pairs.append((j, c, x, rng.random()))
        pairs.sort(key=lambda t: (
            -min((cheb(t[2], h) for h in hz), default=99),
            -t[0], t[3]))
        for _, _, x, _ in pairs:
            if accept_off(x):
                break

    # 4) fill up to min_hz, spread over the reachable lines, prefer junctions
    min_hz = cfg.get('min_hz', 0)
    if len(hz) < min_hz:
        sol = sol_cells()
        extra = []
        for c in cur['dist']:
            moves = b.moves(c, set())
            if len(moves) < 2:
                continue
            for _, p in moves:
                for j, x in enumerate(p):
                    if x in (finish, b.start) or x in sol or x in hz:
                        continue
                    extra.append((len(moves), j, c, x, rng.random()))
        while len(hz) < min_hz and len(hz) < max_hz and extra:
            extra.sort(key=lambda t: (
                -min((cheb(t[3], h) for h in hz), default=99),
                -t[0], -t[1], t[4]))
            placed = False
            for k, (_, _, _, x, _) in enumerate(extra):
                if accept_off(x):
                    extra.pop(k)
                    placed = True
                    break
            if not placed:
                break

    if len(hz) < min_hz:
        STATS['hz:count'] += 1
        return None
    if cur['S'] < smin:
        STATS['hz:lowS'] += 1
        return None
    return hz


# ----------------------------------------------------------------- candidate
def start_clean(b, hazards):
    for d in DIRS:
        p = b.slide(b.start, d) or []
        if any(c in hazards for c in p):
            return False
    return True


def make_candidate(w, h, cfg, rng):
    dens = cfg['density']
    for _ in range(cfg['tries']):
        density = rng.uniform(*dens) if isinstance(dens, (tuple, list)) else dens
        walls = gen_walls(w, h, density, rng)
        start = (rng.randrange(w), rng.randrange(h))
        b = Board(w, h, walls, start=start)
        if not b.free(start):
            continue
        if len(flood(b, walls)) != w * h - len(walls):
            STATS['board:disconnected'] += 1
            continue
        opening = first_lines(b)
        stats = finish_stats(b)
        far = max(w, h) * 0.55
        good = []
        for f, (S, nsol, one) in stats.items():
            if f == start or f in opening:
                continue
            if nsol > cfg['max_nsol']:
                continue
            if not (cfg['Bmin'] <= S <= cfg['Bmax']):
                continue
            if one > cfg.get('max_one', 99) + 2:
                continue
            md = abs(f[0] - start[0]) + abs(f[1] - start[1])
            if md < far:
                continue
            good.append((f, S, nsol, one, md))
        if not good:
            STATS['finish:none'] += 1
            continue

        def fscore(t):
            f, S, nsol, one, md = t
            return (S - cfg['Bmin']) * 2.0 + md * 0.35 - one * 1.2 - (nsol - 1) * 3

        good.sort(key=fscore, reverse=True)
        for f, bs, nsol, one, md in good[:cfg.get('finish_tries', 6)]:
            try:
                hz = place_hazards(b, f, cfg, rng)
            except Exception:
                hz = None
            if hz is None:
                continue
            m = measure(b, f, hz)
            if not m:
                STATS['check:measure'] += 1
                continue
            if not (cfg['Smin'] <= m['S'] <= cfg['Smax']):
                STATS['check:S'] += 1
                continue
            if m['nsol'] > cfg['max_nsol']:
                STATS['check:nsol'] += 1
                continue
            if m['branch'] < cfg['min_branch']:
                STATS['check:branch'] += 1
                continue
            if m['revs'] < cfg.get('min_revs', 0):
                STATS['check:revs'] += 1
                continue
            if m['dS'] < cfg.get('min_dS', 0):
                STATS['check:dS'] += 1
                continue
            if m['one'] > cfg.get('max_one', 99):
                STATS['check:one'] += 1
                continue
            if m['hz'] < cfg.get('min_hz', 0):
                STATS['check:hz'] += 1
                continue
            if m['sep'] < cfg.get('min_sep', 3) - 1:
                STATS['check:sep'] += 1
                continue
            if m.get('hzbox', 0.0) < cfg.get('min_hzbox', 0.0):
                STATS['check:hzbox'] += 1
                continue
            if m['spread'] < cfg.get('min_spread', 0.0):
                STATS['check:spread'] += 1
                continue
            if m['detour'] < cfg.get('min_detour', 0):
                STATS['check:detour'] += 1
                continue
            if m['trap'] < cfg.get('min_trap', 0):
                STATS['check:trap'] += 1
                continue
            if m['stuck'] > 0:
                STATS['check:stuck'] += 1
                continue
            if m['cov'] < cfg.get('min_cov', 0.0):
                STATS['check:cov'] += 1
                continue
            if not start_clean(b, hz):
                STATS['check:start'] += 1
                continue
            b.finish = f
            b.hazards = hz
            STATS['ok'] += 1
            return b, m
    return None


def different(a, b):
    if a.w != b.w:
        return True
    return sum(1 for c in cells_of(a.w, a.h) if (c in a.walls) != (c in b.walls)) >= 2


def far_enough(b, picked, min_cells=None):
    """Reject a candidate that is too similar to the ones already picked."""
    for p in picked:
        if b.start == p.start and b.finish == p.finish:
            return False
        diff = sum(1 for c in cells_of(b.w, b.h) if (c in b.walls) != (c in p.walls))
        if diff < (min_cells or max(6, (b.w * b.h) // 20)):
            return False
    return True


def generate(w, h, cfg, pool_size, seed, max_attempts=None):
    rng = random.Random(seed)
    pool = []
    guard = 0
    cap = max_attempts or max(pool_size * 30, 60)
    while len(pool) < pool_size and guard < cap:
        guard += 1
        r = make_candidate(w, h, cfg, rng)
        if not r:
            continue
        b, m = r
        if any(not different(b, p[0]) or (b.start == p[0].start and b.finish == p[0].finish)
               for p in pool):
            continue
        pool.append((b, m))
    pool.sort(key=lambda t: quality(t[1], cfg), reverse=True)
    return pool


CONFIG = {
    'easy': dict(Smin=5, Smax=7, Starget=6, density=(0.22, 0.30),
                 max_nsol=1, min_branch=3, min_spread=0.45,
                 min_dS=1, max_one=5, min_hz=2, max_hz=3,
                 min_sep=3, min_hzbox=0.30, min_detour=1, min_trap=1,
                 min_cov=0.35, tries=120, finish_tries=5, max_grow=3),
    'medium': dict(Smin=11, Smax=14, Starget=12, density=(0.22, 0.30),
                   max_nsol=1, min_branch=5, min_spread=0.55,
                   min_dS=2, max_one=3, min_hz=3, max_hz=4,
                   min_sep=3, min_hzbox=0.50, min_detour=1, min_trap=2,
                   min_cov=0.3, tries=240, finish_tries=5, max_grow=5),
    'hard': dict(Smin=17, Smax=21, Starget=19, density=(0.24, 0.32),
                 max_nsol=1, min_branch=7, min_spread=0.6,
                 min_dS=2, max_one=3, min_hz=4, max_hz=6,
                 min_sep=4, min_hzbox=0.55, min_detour=1, min_trap=2,
                 min_cov=0.25, tries=360, finish_tries=5, max_grow=5),
}

SECTION = {'easy': (7, 7), 'medium': (10, 10), 'hard': (13, 13)}


def dump(pool, path):
    data = []
    for b, m in pool:
        data.append(dict(w=b.w, h=b.h, walls=sorted(b.walls), start=b.start,
                         finish=b.finish, hazards=sorted(b.hazards), metrics=m))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)


def level_cfg(sect, **over):
    cfg = dict(CONFIG[sect])
    cfg.update(over)
    cfg.setdefault('Starget', (cfg['Smin'] + cfg['Smax']) // 2)
    cfg['Bmin'] = max(4, cfg['Smin'] - cfg.get('max_grow', 4))
    cfg['Bmax'] = cfg['Smax'] - cfg.get('min_dS', 0)
    if cfg['Bmax'] < cfg['Bmin']:
        cfg['Bmax'] = cfg['Bmin']
    return cfg


if __name__ == '__main__':
    sect = sys.argv[1] if len(sys.argv) > 1 else 'easy'
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 99
    w, h = SECTION[sect]
    cfg = level_cfg(sect)
    print('%s %dx%d: generating %d candidates (seed %d)...'
          % (sect, w, h, n, seed), flush=True)
    pool = generate(w, h, cfg, n, seed)
    print('pool %d, S: %s' % (len(pool), sorted(m['S'] for b, m in pool)))
    print('stats:', dict(STATS))
    for i, (b, m) in enumerate(pool[:5]):
        print('#%d S=%d nsol=%d branch=%d revs=%d dS=%d one=%d sep=%d hz=%d'
              % (i, m['S'], m['nsol'], m['branch'], m['revs'], m['dS'],
                 m['one'], m['sep'], m['hz']))
        print(b.to_text())
        print()
    dump(pool, os.path.join(TOOLS, 'pool_%s.json' % sect))
    print('saved pool_%s.json' % sect)
