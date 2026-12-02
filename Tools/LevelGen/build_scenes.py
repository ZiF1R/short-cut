"""Build EscapeFromLabyrinth level scenes from Level_1_1.unity as a template.

Rewritten data: 3 tilemaps (Ground / Walls / Background) and prefab instance
positions (Player, Finish, ShortCircuit*n, Main Camera). Optionally the
pixel-perfect reference resolution can be overridden (--hard-ref).

Usage:
    python build_scenes.py                 # all picked_*.json -> Assets/Scenes/Levels
    python build_scenes.py --hard-ref 480x300
    python build_scenes.py --dry
"""
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, 'Assets')
LEVELS = os.path.join(ASSETS, 'Scenes', 'Levels')
TEMPLATE = os.path.join(LEVELS, 'Level_1_1.unity')
CAMERA_GUID = '049bf1cd2c9125b46a67f2803ec259c1'
PPC_FID = '574346584400089139'

DIRS = [(0, 1), (1, 0), (0, -1), (-1, 0)]
MASK = {(0, 1): 'N', (1, 0): 'E', (0, -1): 'S', (-1, 0): 'W'}
PATH_TILE = {
    frozenset(): 'path-ground',
    frozenset('N'): 'path-top-end',
    frozenset('E'): 'path-right-end',
    frozenset('S'): 'path-bottom-end',
    frozenset('W'): 'path-left-end',
    frozenset('NS'): 'path-vertical',
    frozenset('EW'): 'path-horizontal',
    frozenset('NE'): 'path-top-right-corner',
    frozenset('NW'): 'path-top-left-corner',
    frozenset('SE'): 'path-bottom-right-corner',
    frozenset('SW'): 'path-bottom-left-corner',
    frozenset('NEW'): 'path-triple-top',
    frozenset('SEW'): 'path-triple-bottom',
    frozenset('NSE'): 'path-triple-right',
    frozenset('NSW'): 'path-triple-left',
    frozenset('NESW'): 'path-cross',
}
FRAME = {
    'bl': 'pcb-bottom-left-corner', 'b': 'pcb-bottom-corner',
    'br': 'pcb-bottom-right-corner', 'l': 'pcb-left-corner',
    'r': 'pcb-right-corner', 'tl': 'pcb-top-left-corner',
    't': 'pcb-top-corner', 'tr': 'pcb-top-right-corner',
}
SINGLES = ['chip-single', 'condensator-single', 'condensator-small-single',
           'resistor-small-single-vertical-blue',
           'resistor-small-single-horizontal-red']


# ------------------------------------------------------------------ parsing
def split_docs(raw):
    parts = re.split(r'(?m)^(--- !u!\d+ &-?\d+(?: stripped)?)[ \t]*\r?\n', raw)
    head = parts[0]
    docs = []
    for i in range(1, len(parts), 2):
        hdr, body = parts[i], parts[i + 1]
        m = re.match(r'--- !u!(\d+) &(-?\d+)', hdr)
        docs.append(dict(hdr=hdr, cls=m.group(1), fid=m.group(2), body=body,
                         stripped='stripped' in hdr))
    return head, docs


GUID_PATH = None


def guid_path():
    global GUID_PATH
    if GUID_PATH is None:
        GUID_PATH = {}
        for d, _, fs in os.walk(ASSETS):
            for fn in fs:
                if fn.endswith('.meta'):
                    p = os.path.join(d, fn)
                    t = open(p, encoding='utf-8', errors='replace').read(300)
                    m = re.search(r'guid: (\w+)', t)
                    if m:
                        GUID_PATH[m.group(1)] = p[:-5]
    return GUID_PATH


NAME_GUID = None


def name_guid():
    global NAME_GUID
    if NAME_GUID is None:
        NAME_GUID = {}
        for d, _, fs in os.walk(os.path.join(ASSETS, '_Game', 'GameAssets', 'Sprites', 'Tiles')):
            for fn in fs:
                if fn.endswith('.asset'):
                    p = os.path.join(d, fn)
                    t = open(p + '.meta', encoding='utf-8', errors='replace').read(200)
                    m = re.search(r'guid: (\w+)', t)
                    if m:
                        NAME_GUID[fn[:-6]] = m.group(1)
    return NAME_GUID


class Vocab:
    def __init__(self, body):
        self.assets = [(m.group(1), m.group(2)) for m in re.finditer(
            r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 2\}', body)]
        self.sprites = [(m.group(1), m.group(2)) for m in re.finditer(
            r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 3\}', body)]
        self.by_guid = {g: i for i, (_, g) in enumerate(self.assets)}
        ca = body[body.index('  m_TileColorArray:'):body.index('  m_TileObjectToInstantiateArray:')]
        self.colors = re.findall(r'    m_Data: (\{[^}]*\})', ca)
        self.a2s = {}
        for m in re.finditer(r'm_TileIndex: (\d+)\n\s*m_TileSpriteIndex: (\d+)', body):
            self.a2s[int(m.group(1))] = int(m.group(2))

    def ensure(self, asset_guid):
        if asset_guid in self.by_guid:
            return
        path = guid_path()[asset_guid]
        txt = open(path, encoding='utf-8', errors='replace').read()
        fid = re.search(r'^--- !u!114 &(-?\d+)', txt, re.M).group(1)
        self.assets.append((fid, asset_guid))
        self.by_guid[asset_guid] = len(self.assets) - 1
        sp = re.search(r'm_Sprite: \{fileID: (-?\d+), guid: (\w+), type: 3\}', txt)
        if sp:
            key = (sp.group(1), sp.group(2))
            if key not in self.sprites:
                self.sprites.append(key)

    def sprite_index(self, asset_guid):
        ai = self.by_guid[asset_guid]
        if ai in self.a2s:
            return self.a2s[ai]
        path = guid_path()[asset_guid]
        t = open(path, encoding='utf-8', errors='replace').read()
        m = re.search(r'm_Sprite: \{fileID: (-?\d+), guid: (\w+), type: 3\}', t)
        if not m:
            raise ValueError('tile %s has no sprite' % path)
        key = (m.group(1), m.group(2))
        for i, sp in enumerate(self.sprites):
            if sp == key:
                return i
        raise ValueError('sprite %s not in tilemap sprite array' % (key,))


TILE_TMPL = ('  - first: {x: %d, y: %d, z: 0}\n'
             '    second:\n'
             '      serializedVersion: 2\n'
             '      m_TileIndex: %d\n'
             '      m_TileSpriteIndex: %d\n'
             '      m_TileMatrixIndex: 0\n'
             '      m_TileColorIndex: %d\n'
             '      m_TileObjectToInstantiateIndex: 65535\n'
             '      dummyAlignment: 0\n'
             '      m_AllTileFlags: 1073741825\n')


def rebuild_tilemap(body, tiles, vocab, color_idx=1):
    for g in tiles.values():
        vocab.ensure(g)
    cells = sorted(tiles.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    chunks = []
    used_a, used_s = {}, {}
    for (x, y), g in cells:
        ai = vocab.by_guid[g]
        si = vocab.sprite_index(g)
        used_a[ai] = used_a.get(ai, 0) + 1
        used_s[si] = used_s.get(si, 0) + 1
        chunks.append(TILE_TMPL % (x, y, ai, si, color_idx))

    head = body[:body.index('  m_Tiles:')]
    tail = body[body.index('  m_AnimationFrameRate:'):]

    assets_txt = '  m_TileAssetArray:\n'
    for i, (fid, g) in enumerate(vocab.assets):
        assets_txt += ('  - serializedVersion: 2\n    m_RefCount: %d\n'
                       '    m_Data: {fileID: %s, guid: %s, type: 2}\n'
                       % (used_a.get(i, 0), fid, g))
    sprites_txt = '  m_TileSpriteArray:\n'
    for i, (fid, g) in enumerate(vocab.sprites):
        sprites_txt += ('  - serializedVersion: 2\n    m_RefCount: %d\n'
                        '    m_Data: {fileID: %s, guid: %s, type: 3}\n'
                        % (used_s.get(i, 0), fid, g))
    colors_txt = '  m_TileColorArray:\n'
    for i, c in enumerate(vocab.colors):
        colors_txt += ('  - serializedVersion: 2\n    m_RefCount: %d\n    m_Data: %s\n'
                       % (len(cells) if i == color_idx else 0, c))
    obj = re.search(r'  m_TileObjectToInstantiateArray:(.*?)\n  m_AnimationFrameRate:',
                    body, re.S)
    obj_txt = '  m_TileObjectToInstantiateArray:' + obj.group(1) + '\n'

    out = (head + '  m_Tiles:\n' + ''.join(chunks)
           + '  m_AnimatedTiles: {}\n'
           + assets_txt + sprites_txt + colors_txt + obj_txt + tail)
    xs = [c[0] for c, _ in cells]
    ys = [c[1] for c, _ in cells]
    out = re.sub(r'm_Origin: \{[^}]*\}',
                 'm_Origin: {x: %d, y: %d, z: 0}' % (min(xs), min(ys)), out)
    out = re.sub(r'm_Size: \{[^}]*\}',
                 'm_Size: {x: %d, y: %d, z: 1}' % (max(xs) - min(xs) + 1,
                                                    max(ys) - min(ys) + 1), out)
    return out


# ------------------------------------------------------------- level content
def ground_tiles(w, h, walls):
    free = {(x, y) for y in range(h) for x in range(w)} - walls
    out = {}
    for (x, y) in free:
        mask = frozenset(MASK[d] for d in DIRS if (x + d[0], y + d[1]) in free)
        out[(x, y)] = PATH_TILE[mask]
    return out


def wall_tiles(w, h, walls, rng):
    out = {}
    for x in range(-1, w + 1):
        out[(x, -1)] = FRAME['b']
        out[(x, h)] = FRAME['t']
    for y in range(0, h):
        out[(-1, y)] = FRAME['l']
        out[(w, y)] = FRAME['r']
    out[(-1, -1)] = FRAME['bl']
    out[(w, -1)] = FRAME['br']
    out[(-1, h)] = FRAME['tl']
    out[(w, h)] = FRAME['tr']

    def wall(c):
        return c in walls

    singles = list(SINGLES)
    rng.shuffle(singles)
    for c in sorted(walls, key=lambda p: (p[1], p[0])):
        x, y = c
        above, below = wall((x, y + 1)), wall((x, y - 1))
        left, right = wall((x - 1, y)), wall((x + 1, y))
        color = rng.choice(['red', 'blue'])
        if right and not left:
            name = 'chip-left'
        elif left and not right:
            name = 'chip-right'
        elif above and not below:
            name = 'resistor-small-top-' + color
        elif below and not above:
            name = 'resistor-small-bottom-' + color
        elif rng.random() < 0.5:
            name = 'chip-single' if rng.random() < 0.5 else 'condensator-single'
        else:
            name = singles.pop() if singles else 'condensator-small-single'
        out[c] = name
    return out


def background_tiles(w, h, view_w, view_h):
    cx, cy = w / 2.0, h / 2.0
    x0, x1 = int(cx - view_w / 2) - 1, int(cx + view_w / 2) + 1
    y0, y1 = int(cy - view_h / 2) - 1, int(cy + view_h / 2) + 1
    out = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            out[(x, y)] = 'path-ground'
    for y in range(-1, h + 1):
        for x in range(-1, w + 1):
            out[(x, y)] = 'pcb-bg'
    return out


# ------------------------------------------------------------- scene editing
def set_pos(block, fx, fy, fz=None):
    m = re.search(r'target: \{fileID: (-?\d+),[^}]*\}\s*\n\s*propertyPath: m_LocalPosition\.x',
                  block)
    if not m:
        raise ValueError('no position override in prefab instance')
    tgt = m.group(1)
    for axis, val in (('x', fx), ('y', fy), ('z', fz)):
        if val is None:
            continue
        pat = (r'(target: \{fileID: %s,[^}]*\}\s*\n\s*propertyPath: m_LocalPosition\.%s\s*\n'
               r'\s*value: )[^\n]*' % (tgt, axis))
        block = re.sub(pat, lambda mm: mm.group(1) + ('%g' % val), block)
    return block


def set_ppc(block, ref_x, ref_y):
    extra = ''
    for key, val in (('m_RefResolutionX', ref_x), ('m_RefResolutionY', ref_y)):
        extra += ('    - target: {fileID: %s, guid: %s, type: 3}\n'
                  '      propertyPath: %s\n      value: %d\n'
                  '      objectReference: {fileID: 0}\n' % (PPC_FID, CAMERA_GUID, key, val))
    return block.replace('    m_RemovedComponents: []',
                         extra + '    m_RemovedComponents: []', 1)


def build(data, out_path, ppc_ref=None):
    w, h = data['w'], data['h']
    walls = {tuple(c) for c in data['walls']}
    start = tuple(data['start'])
    finish = tuple(data['finish'])
    hazards = [tuple(c) for c in data['hazards']]

    raw = open(TEMPLATE, encoding='utf-8', errors='replace').read()
    head, docs = split_docs(raw)

    by_name = {}
    for d in docs:
        if d['cls'] == '1':
            m = re.search(r'^  m_Name: (.*)$', d['body'], re.M)
            if m:
                by_name.setdefault(m.group(1), d['fid'])

    tm = {}
    for d in docs:
        if d['cls'] == '1839735485':
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
            for nm in ('Ground', 'Walls', 'Background'):
                if by_name.get(nm) == go:
                    tm[nm] = d

    tr = {}
    for d in docs:
        if d['cls'] in ('4', '224') and not d['stripped']:
            go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d['body']).group(1)
            fa = re.search(r'm_Father: \{fileID: (-?\d+)\}', d['body'])
            p = re.search(r'm_LocalPosition: \{x: (-?[\d.eE+-]+), y: (-?[\d.eE+-]+)',
                          d['body'])
            tr[d['fid']] = [go, fa.group(1) if fa else '0',
                            (float(p.group(1)), float(p.group(2))) if p else (0.0, 0.0)]
    cache = {}

    def wpos(f):
        if f in cache:
            return cache[f]
        if f == '0' or f not in tr:
            return (0.0, 0.0)
        g, fa, p = tr[f]
        bx, by = wpos(fa)
        cache[f] = (bx + p[0], by + p[1])
        return cache[f]

    voc = {nm: Vocab(d['body']) for nm, d in tm.items()}
    ng = name_guid()

    gt = {c: ng[n] for c, n in ground_tiles(w, h, walls).items()}
    wt = {c: ng[n] for c, n in wall_tiles(w, h, walls, random.Random(7)).items()}
    view = (20.0, 12.5) if ppc_ref is None else (ppc_ref[0] / 16.0, ppc_ref[1] / 16.0)
    bt = {c: ng[n] for c, n in background_tiles(w, h, *view).items()}

    tm['Ground']['body'] = rebuild_tilemap(tm['Ground']['body'], gt, voc['Ground'], 1)
    tm['Walls']['body'] = rebuild_tilemap(tm['Walls']['body'], wt, voc['Walls'], 1)
    tm['Background']['body'] = rebuild_tilemap(tm['Background']['body'], bt, voc['Background'], 0)

    env = wpos('1011186961')     # Finish parent
    system = wpos('8942323')     # Player + Camera parent

    sc_blocks, cam = [], None
    for d in docs:
        if d['cls'] != '1001':
            continue
        src = re.search(r'm_SourcePrefab: \{fileID: \d+, guid: (\w+)', d['body']).group(1)[:8]
        if src == 'e96ff6f6':
            d['body'] = set_pos(d['body'], start[0] + 0.5 - system[0],
                                start[1] + 0.5 - system[1])
        elif src == '30db4062':
            d['body'] = set_pos(d['body'], finish[0] + 0.5 - env[0],
                                finish[1] + 0.5 - env[1])
        elif src == 'b1b7cb83':
            sc_blocks.append(d)
        elif src == '049bf1cd':
            cam = d
            d['body'] = set_pos(d['body'], w / 2.0 - system[0], h / 2.0 - system[1], -10)
            if ppc_ref:
                d['body'] = set_ppc(d['body'], *ppc_ref)

    if not sc_blocks:
        raise ValueError('template has no ShortCircuit instance')
    base = sc_blocks[0]
    extra = []
    for i, hz in enumerate(hazards):
        if i == 0:
            base['body'] = set_pos(base['body'], hz[0] + 0.5, hz[1] + 0.5)
        else:
            body = set_pos(base['body'], hz[0] + 0.5, hz[1] + 0.5)
            extra.append('--- !u!1001 &%d\n%s' % (700000000000000000 + i, body))
    drop = {id(x) for x in sc_blocks[1:]}
    docs = [d for d in docs if id(d) not in drop]

    out = head + ''.join(d['hdr'] + '\n' + d['body'] for d in docs)
    if extra:
        marker = '--- !u!1660057539 &9223372036854775807'
        if marker in out:
            i = out.index(marker)
            out = out[:i] + ''.join(extra) + out[i:]
        else:
            if not out.endswith('\n'):
                out += '\n'
            out += ''.join(extra)
    open(out_path, 'w', encoding='utf-8', newline='\n').write(out)
    return out_path


META = ('fileFormatVersion: 2\n'
        'guid: %s\n'
        'DefaultImporter:\n'
        '  externalObjects: {}\n'
        '  userData: \n'
        '  assetBundleName: \n'
        '  assetBundleVariant: \n')

BUILD_SETTINGS = os.path.join(ROOT, 'ProjectSettings', 'EditorBuildSettings.asset')


def write_meta(path, guid):
    open(path + '.meta', 'w', encoding='utf-8', newline='\n').write(META % guid)


def scene_guid(scene_path, name):
    """Reuse the guid from an existing .meta, otherwise make a stable one."""
    meta = scene_path + '.meta'
    if os.path.exists(meta):
        m = re.search(r'guid: (\w+)',
                      open(meta, encoding='utf-8', errors='replace').read(300))
        if m:
            return m.group(1)
    import hashlib
    return hashlib.md5(('LevelGen:' + name).encode('utf-8')).hexdigest()


def update_build_settings(scene_paths):
    """Add the scenes to Build Settings (existing entries keep their order)."""
    raw = open(BUILD_SETTINGS, encoding='utf-8', errors='replace').read()
    bak = BUILD_SETTINGS + '.bak'
    if not os.path.exists(bak):
        open(bak, 'w', encoding='utf-8', newline='\n').write(raw)

    entries = re.findall(r'  - enabled: (\d)\n    path: ([^\n]+)\n    guid: (\w+)', raw)
    blocks = ['  - enabled: %s\n    path: %s\n    guid: %s\n' % e for e in entries]
    have = {p for _, p, _ in entries}
    added = 0
    for p in scene_paths:
        p = p.replace('\\', '/')
        if p in have:
            continue
        name = os.path.basename(p)[:-len('.unity')]
        guid = scene_guid(os.path.join(ROOT, p.replace('/', os.sep)), name)
        blocks.append('  - enabled: 1\n    path: %s\n    guid: %s\n' % (p, guid))
        have.add(p)
        added += 1

    head = raw[:raw.index('  m_Scenes:') + len('  m_Scenes:\n')]
    tail = raw[raw.index('  m_configObjects:'):]
    open(BUILD_SETTINGS, 'w', encoding='utf-8', newline='\n').write(
        head + ''.join(blocks) + tail)
    return added


def main():
    argv = sys.argv[1:]
    dry = '--dry' in argv
    ref = None
    if '--hard-ref' in argv:
        val = argv[argv.index('--hard-ref') + 1]
        ref = tuple(int(v) for v in val.lower().split('x'))

    files = [f for f in ('picked_easy.json', 'picked_medium.json', 'picked_hard.json')
             if os.path.exists(os.path.join(TOOLS, f))]
    if not files:
        print('no picked_*.json in %s -- run select.py first' % TOOLS)
        return 1

    built = []
    for f in files:
        for lv in json.load(open(os.path.join(TOOLS, f), encoding='utf-8')):
            use_ref = ref if (ref and lv['scene'].startswith('Level_3_')) else None
            out = os.path.join(LEVELS, lv['scene'] + '.unity')
            print('%-10s %2dx%-2d hazards=%d ref=%s -> %s'
                  % (lv['scene'], lv['w'], lv['h'], len(lv['hazards']),
                     use_ref or 'template', out))
            if not dry:
                build(lv, out, use_ref)
                write_meta(out, scene_guid(out, lv['scene']))
            built.append(out)

    if dry:
        print('dry run, nothing written')
        return 0
    added = update_build_settings([os.path.relpath(p, ROOT) for p in built])
    print('build settings: +%d scene(s)' % added)
    return 0


if __name__ == '__main__':
    sys.exit(main())
