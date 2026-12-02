"""Calibrate achievable S bands with the current constraints."""
import sys
import time
sys.path.insert(0, r'D:\Documents\Gamedev\Projects\EscapeFromLabyrinth\Tools\LevelGen')
from generate import generate, level_cfg, STATS, SECTION

BANDS = {
    'easy': [(5, 7, 1), (6, 8, 1), (7, 9, 1), (8, 10, 1)],
    'medium': [(9, 11, 2), (11, 13, 2), (12, 14, 2), (13, 15, 2), (14, 16, 2), (15, 17, 2)],
    'hard': [(14, 16, 2), (16, 18, 2), (17, 19, 2), (18, 20, 2), (19, 21, 2), (20, 22, 2)],
}


def run(sect, smin, smax, ds, attempts, seed):
    w, h = SECTION[sect]
    cfg = level_cfg(sect, Smin=smin, Smax=smax, Starget=(smin + smax) // 2,
                    min_dS=ds)
    STATS.clear()
    t = time.time()
    pool = generate(w, h, cfg, 3, seed, max_attempts=attempts)
    dt = time.time() - t
    ok = STATS['ok']
    ss = sorted(m['S'] for b, m in pool)
    if pool:
        b, m = pool[0]
        mi = (m['S'], m['branch'], m['hz'], m['dS'], m['one'], m['sep'],
              m['stuck'], m['cov'])
        print('%-6s %2d-%2d ds%d  %3d/%3d ok  %5.1fs  S=%s  best=%s'
              % (sect, smin, smax, ds, ok, attempts, dt, ss, mi), flush=True)
    else:
        print('%-6s %2d-%2d ds%d  %3d/%3d ok  %5.1fs  NONE  %s'
              % (sect, smin, smax, ds, ok, attempts, dt,
                 dict((k, v) for k, v in STATS.items() if k != 'ok')), flush=True)


if __name__ == '__main__':
    only = sys.argv[1] if len(sys.argv) > 1 else None
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    for sect, bands in BANDS.items():
        if only and only != sect:
            continue
        for smin, smax, ds in bands:
            run(sect, smin, smax, ds, n, seed)
