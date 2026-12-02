"""Independent sanity checks for picked_*.json (uses only slide.py)."""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from slide import Board, DIRS, OPP  # noqa: E402


def bfs_reach(b, hz, finish=None):
    finish = b.finish if finish is None else finish
    dist = {b.start: 0}
    q = [b.start]
    while q:
        c = q.pop(0)
        for d, p in b.moves(c, hz):
            if finish in p:          # the level ends here, the stop never happens
                continue
            s = p[-1]
            if s not in dist:
                dist[s] = dist[c] + 1
                q.append(s)
    return dist


def stuck_count(b, hz):
    dist = bfs_reach(b, hz)
    back, win = {}, set()
    for c in dist:
        for d, p in b.moves(c, hz):
            if b.finish in p:
                win.add(c)
            else:
                back.setdefault(p[-1], set()).add(c)
    good, q = set(win), list(win)
    while q:
        s = q.pop()
        for c in back.get(s, ()):
            if c not in good:
                good.add(c)
                q.append(c)
    return len(set(dist) - good)


def free_connected(b):
    free = {(x, y) for y in range(b.h) for x in range(b.w)} - b.walls
    seen, q = {b.start}, [b.start]
    while q:
        x, y = q.pop()
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if n in free and n not in seen:
                seen.add(n)
                q.append(n)
    return len(seen) == len(free)


def check(path):
    levels = json.load(open(path, encoding='utf-8'))
    ok = True
    for lv in levels:
        b = Board(lv['w'], lv['h'], {tuple(c) for c in lv['walls']},
                  tuple(lv['start']), tuple(lv['finish']),
                  {tuple(c) for c in lv['hazards']})
        problems = []
        if not free_connected(b):
            problems.append('free area not connected')
        r = b.solve()
        if r['S'] is None:
            problems.append('unsolvable')
        else:
            if r['S'] != lv['metrics']['S']:
                problems.append('S %s != plan %s' % (r['S'], lv['metrics']['S']))
            if r['nsol'] != lv['metrics']['nsol']:
                problems.append('nsol %s != plan %s' % (r['nsol'], lv['metrics']['nsol']))
        if b.finish in b.walls or b.start in b.walls:
            problems.append('start/finish on a wall')
        if b.finish in b.hazards or b.start in b.hazards:
            problems.append('hazard on start/finish')
        if lv['metrics']['stuck'] != 0 or stuck_count(b, b.hazards):
            problems.append('soft-lock: %d stuck stops' % stuck_count(b, b.hazards))
        if len(b.hazards) < 2:
            problems.append('too few hazards')
        hs = sorted(b.hazards)
        sep = min((max(abs(a[0] - c[0]), abs(a[1] - c[1]))
                   for i, a in enumerate(hs) for c in hs[i + 1:]), default=99)
        if sep != lv['metrics']['sep']:
            problems.append('sep %s != plan %s' % (sep, lv['metrics']['sep']))
        # every hazard must be crossed by at least one legal move
        useless = []
        for h in b.hazards:
            crossed = False
            for c in bfs_reach(b, set()):
                for d, p in b.moves(c, set()):
                    if h in p:
                        crossed = True
                        break
                if crossed:
                    break
            if not crossed:
                useless.append(h)
        if useless:
            problems.append('decorative hazards %s' % useless)
        # opening lines must be clean
        for d in DIRS:
            if any(c in b.hazards for c in (b.slide(b.start, d) or [])):
                problems.append('hazard on an opening line')
                break
        m = lv['metrics']
        print('%-10s %2dx%-2d S=%-2d nsol=%d hz=%d sep=%d one=%d dS=%d '
              'detour=%d trap=%d stuck=%d cov=%.2f  %s'
              % (lv['scene'], b.w, b.h, m['S'], m['nsol'], m['hz'], m['sep'],
                 m['one'], m['dS'], m['detour'], m['trap'], m['stuck'],
                 m['cov'], 'OK' if not problems else 'FAIL: ' + '; '.join(problems)))
        ok &= not problems
    return ok


if __name__ == '__main__':
    files = sys.argv[1:] or [os.path.join(TOOLS, f) for f in
                             ('picked_easy.json', 'picked_medium.json',
                              'picked_hard.json')]
    allok = True
    for f in files:
        allok &= check(f)
    sys.exit(0 if allok else 1)
