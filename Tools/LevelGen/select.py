"""Pick the final levels for the whole game, one difficulty step at a time.

The curve is set per scene (see PLAN). Each level is generated with its own
constraints and the best candidate that is not a copy of an already picked
level wins. Everything is deterministic for a given seed.

Usage:
    python select.py            # all sections -> picked_*.json
    python select.py medium     # one section
"""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from generate import (CONFIG, SECTION, STATS, generate, level_cfg, quality,  # noqa: E402
                      far_enough, dump)

# scene -> difficulty step.  Smin..Smax = slides in the optimal route,
# Starget = what quality() aims at (top of the band = steepest curve).
PLAN = {
    'easy': [
        dict(scene='Level_1_2', Smin=6, Smax=7, Starget=7, min_dS=1,
             min_hz=2, max_hz=3, min_sep=3, min_hzbox=0.30, max_one=4,
             min_branch=3, min_spread=0.45, min_cov=0.40, min_trap=1,
             min_detour=1),
        dict(scene='Level_1_3', Smin=9, Smax=10, Starget=10, min_dS=2,
             min_hz=3, max_hz=3, min_sep=3, min_hzbox=0.35, max_one=3,
             min_branch=4, min_spread=0.50, min_cov=0.40, min_trap=2,
             min_detour=1),
    ],
    'medium': [
        dict(scene='Level_2_1', Smin=11, Smax=12, Starget=12, min_dS=2,
             min_hz=3, max_hz=4, min_sep=3, min_hzbox=0.50, max_one=3,
             min_branch=5, min_spread=0.55, min_cov=0.35, min_trap=2,
             min_detour=1),
        dict(scene='Level_2_2', Smin=12, Smax=13, Starget=13, min_dS=2,
             min_hz=3, max_hz=4, min_sep=3, min_hzbox=0.50, max_one=3,
             min_branch=5, min_spread=0.55, min_cov=0.35, min_trap=2,
             min_detour=1),
        dict(scene='Level_2_3', Smin=13, Smax=14, Starget=14, min_dS=2,
             min_hz=3, max_hz=4, min_sep=3, min_hzbox=0.50, max_one=2,
             min_branch=6, min_spread=0.55, min_cov=0.33, min_trap=2,
             min_detour=1),
        dict(scene='Level_2_4', Smin=14, Smax=15, Starget=15, min_dS=3,
             min_hz=4, max_hz=4, min_sep=3, min_hzbox=0.50, max_one=2,
             min_branch=6, min_spread=0.55, min_cov=0.32, min_trap=2,
             min_detour=1),
        dict(scene='Level_2_5', Smin=15, Smax=16, Starget=16, min_dS=3,
             min_hz=4, max_hz=5, min_sep=3, min_hzbox=0.55, max_one=2,
             min_branch=7, min_spread=0.55, min_cov=0.30, min_trap=2,
             min_detour=1),
    ],
    'hard': [
        dict(scene='Level_3_1', Smin=17, Smax=18, Starget=18, min_dS=2,
             min_hz=4, max_hz=5, min_sep=4, min_hzbox=0.55, max_one=2,
             min_branch=7, min_spread=0.60, min_cov=0.30, min_trap=2,
             min_detour=1),
        dict(scene='Level_3_2', Smin=19, Smax=20, Starget=20, min_dS=3,
             min_hz=4, max_hz=5, min_sep=4, min_hzbox=0.60, max_one=2,
             min_branch=8, min_spread=0.62, min_cov=0.28, min_trap=3,
             min_detour=1),
        dict(scene='Level_3_3', Smin=21, Smax=22, Starget=22, min_dS=3,
             min_hz=5, max_hz=6, min_sep=4, min_hzbox=0.60, max_one=1,
             min_branch=8, min_spread=0.65, min_cov=0.25, min_trap=3,
             min_detour=1),
    ],
}


def pick_level(sect, plan, seed, picked, pool_size=10, tries=3):
    w, h = SECTION[sect]
    cfg = level_cfg(sect, **{k: v for k, v in plan.items() if k != 'scene'})
    best = None
    for t in range(tries):
        STATS.clear()
        pool = generate(w, h, cfg, pool_size, seed + t * 977)
        for b, m in pool:
            if not far_enough(b, [p[0] for p in picked]):
                continue
            q = quality(m, cfg)
            if best is None or q > best[0]:
                best = (q, b, m)
        if best is not None:
            break
    return best


def show(scene, b, m):
    print('%-10s S=%-2d nsol=%d branch=%-2d dS=%d detour=%d trap=%d '
          'one=%d sep=%d hz=%d spread=%.2f cov=%.2f stuck=%d'
          % (scene, m['S'], m['nsol'], m['branch'], m['dS'], m['detour'],
             m['trap'], m['one'], m['sep'], m['hz'], m['spread'], m['cov'],
             m['stuck']))
    print(b.to_text())
    print()


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    seed0 = int(sys.argv[2]) if len(sys.argv) > 2 else 2027
    missing = 0
    for sect in ('easy', 'medium', 'hard'):
        if only and only != sect:
            continue
        picked = []
        data = []
        print('=' * 70)
        print(sect.upper())
        print('=' * 70)
        for i, plan in enumerate(PLAN[sect]):
            got = pick_level(sect, plan, seed0 + i * 131, picked)
            if got is None:
                print('MISS %s: no candidate matched' % plan['scene'])
                missing += 1
                continue
            q, b, m = got
            picked.append((b, m))
            show(plan['scene'], b, m)
            data.append(dict(scene=plan['scene'], w=b.w, h=b.h,
                             walls=sorted(b.walls), start=b.start,
                             finish=b.finish, hazards=sorted(b.hazards),
                             metrics=m))
        out = os.path.join(TOOLS, 'picked_%s.json' % sect)
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=1)
        print('saved %s (%d levels)' % (os.path.basename(out), len(data)))
    if missing:
        print('WARNING: %d level(s) could not be filled' % missing)


if __name__ == '__main__':
    main()
