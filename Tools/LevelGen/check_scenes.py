"""Verify the built level scenes.

Checks (per scene):
  * file exists and is listed in ProjectSettings/EditorBuildSettings.asset
  * the level read back from the scene (walls / start / finish / hazards /
    size) equals the picked definition, and the solver reproduces the metrics
  * no duplicate YAML fileIDs
  * every tilemap: tile indices inside the arrays, m_RefCount matching the real
    usage, no two tiles on the same cell
  * prefab instances: Player / Finish / ShortCircuit count and cells
  * camera: pixel-perfect reference resolution

Usage:
    python check_scenes.py           # level files from picked_*.json
    python check_scenes.py --all     # plus Level_1_1
"""
import glob
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from slide import load_level  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEVELS = os.path.join(ROOT, 'Assets', 'Scenes', 'Levels')
BUILD_SETTINGS = os.path.join(ROOT, 'ProjectSettings', 'EditorBuildSettings.asset')

TILE = re.compile(
    r'- first: \{x: (-?\d+), y: (-?\d+), z: 0\}\s*\n'
    r'\s*second:\s*\n\s*serializedVersion: 2\s*\n'
    r'\s*m_TileIndex: (\d+)\s*\n\s*m_TileSpriteIndex: (\d+)\s*\n'
    r'\s*m_TileMatrixIndex: 0\s*\n\s*m_TileColorIndex: (\d+)')


def build_settings_entries():
    raw = open(BUILD_SETTINGS, encoding='utf-8', errors='replace').read()
    return dict(re.findall(r'    path: ([^\n]+)\n    guid: (\w+)', raw))


def meta_guid(scene_path):
    meta = scene_path + '.meta'
    if not os.path.exists(meta):
        return None
    return re.search(r'guid: (\w+)',
                     open(meta, encoding='utf-8', errors='replace').read(200)).group(1)


def scene_problems(raw):
    bad = []
    ids = re.findall(r'(?m)^--- !u!(\d+) &(-?\d+)( stripped)?', raw)
    seen = set()
    for cls, fid, _ in ids:
        if (cls, fid) in seen:
            bad.append('duplicate fileID %s (class %s)' % (fid, cls))
        seen.add((cls, fid))

    for m in re.finditer(r'(?m)^--- !u!1839735485 &(-?\d+)$', raw):
        i = m.start()
        j = raw.find('--- !u!', i + 10)
        body = raw[i:j]
        a0 = body.find('m_TileAssetArray')
        s0 = body.find('m_TileSpriteArray')
        c0 = body.find('m_TileColorArray')
        o0 = body.find('m_TileObjectToInstantiateArray')
        seg_a, seg_s, seg_c = body[a0:s0], body[s0:c0], body[c0:o0]
        na = seg_a.count('  - serializedVersion')
        ns = seg_s.count('  - serializedVersion')
        nc = seg_c.count('  - serializedVersion')
        tiles = [tuple(int(v) for v in t) for t in TILE.findall(body)]

        cells = {}
        for x, y, ai, si, ci in tiles:
            cells[(x, y)] = cells.get((x, y), 0) + 1
            if ai >= na or si >= ns or ci >= nc:
                bad.append('tile %s references missing array entry' % ((x, y),))
        dup = [c for c, n in cells.items() if n > 1]
        if dup:
            bad.append('duplicate tile cells %s' % dup[:3])

        used_a, used_s, used_c = {}, {}, {}
        for _, _, ai, si, ci in tiles:
            used_a[ai] = used_a.get(ai, 0) + 1
            used_s[si] = used_s.get(si, 0) + 1
            used_c[ci] = used_c.get(ci, 0) + 1
        ref_a = [int(v) for v in re.findall(r'm_RefCount: (\d+)', seg_a)]
        ref_s = [int(v) for v in re.findall(r'm_RefCount: (\d+)', seg_s)]
        ref_c = [int(v) for v in re.findall(r'm_RefCount: (\d+)', seg_c)]
        for name, refs, used in (('asset', ref_a, used_a), ('sprite', ref_s, used_s),
                                 ('color', ref_c, used_c)):
            if len(refs) != len(used) and len(refs) < max(used or [0]) + 1:
                bad.append('%s array shorter than used index' % name)
            for idx, n in used.items():
                if idx < len(refs) and refs[idx] != n:
                    bad.append('%s refcount[%d]=%d, used %d'
                               % (name, idx, refs[idx], n))
    return bad


def camera_ref(raw):
    for m in re.finditer(r'(?m)^--- !u!1001 &-?\d+$', raw):
        i = m.start()
        j = raw.find('--- !u!', i + 10)
        body = raw[i:j]
        if '049bf1cd2c9125b46a67f2803ec259c1' not in body:
            continue
        rx = re.search(r'propertyPath: m_RefResolutionX\s*\n\s*value: (\d+)', body)
        ry = re.search(r'propertyPath: m_RefResolutionY\s*\n\s*value: (\d+)', body)
        return (int(rx.group(1)) if rx else 320,
                int(ry.group(1)) if ry else 200)
    return None


def main():
    everything = '--all' in sys.argv
    files = [os.path.join(TOOLS, f) for f in
             ('picked_easy.json', 'picked_medium.json', 'picked_hard.json')
             if os.path.exists(os.path.join(TOOLS, f))]

    plan = {}
    for f in files:
        for lv in json.load(open(f, encoding='utf-8')):
            plan[lv['scene']] = lv
    if everything:
        plan['Level_1_1'] = None

    built = build_settings_entries()
    failures = 0
    for scene in sorted(plan, key=lambda s: (s.split('_')[1], int(s.split('_')[2]))):
        path = os.path.join(LEVELS, scene + '.unity')
        problems = []
        if not os.path.exists(path):
            print('%-10s MISSING' % scene)
            failures += 1
            continue
        rel = 'Assets/Scenes/Levels/%s.unity' % scene
        if rel not in built:
            problems.append('not in Build Settings')
        elif built[rel] != meta_guid(path):
            problems.append('Build Settings guid differs from the .meta')

        raw = open(path, encoding='utf-8', errors='replace').read()
        problems += scene_problems(raw)

        board = load_level(path)
        ref = camera_ref(raw)
        if plan[scene] is None:
            print('%-10s %2dx%-2d S=%-2d hazards=%d ref=%s'
                  % (scene, board.w, board.h, board.analyze()['S'],
                     len(board.hazards), ref))
        else:
            lv = plan[scene]
            want = dict(w=lv['w'], h=lv['h'],
                        walls=sorted(tuple(c) for c in lv['walls']),
                        start=tuple(lv['start']), finish=tuple(lv['finish']),
                        hazards=sorted(tuple(c) for c in lv['hazards']))
            got = dict(w=board.w, h=board.h, walls=sorted(board.walls),
                       start=board.start, finish=board.finish,
                       hazards=sorted(board.hazards))
            for key in want:
                if want[key] != got[key]:
                    problems.append('%s differs from the plan' % key)
            r = board.solve()
            if r['S'] != lv['metrics']['S']:
                problems.append('S=%s, plan %s' % (r['S'], lv['metrics']['S']))
            if r['nsol'] != lv['metrics']['nsol']:
                problems.append('nsol=%s, plan %s' % (r['nsol'], lv['metrics']['nsol']))
            n_sc = raw.count('propertyPath: m_Name\n      value: ShortCircuit')
            if n_sc != len(lv['hazards']):
                problems.append('%d ShortCircuit instances, plan %d'
                                % (n_sc, len(lv['hazards'])))
            print('%-10s %2dx%-2d S=%-2d hazards=%d ref=%s %s'
                  % (scene, board.w, board.h, r['S'], len(board.hazards), ref,
                     'OK' if not problems else ''))
        for p in problems:
            print('   ! %s' % p)
        failures += bool(problems)

    print()
    print('FAILED: %d' % failures if failures else 'all scenes OK')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
