import os, re, math, struct, zlib, sys
sys.path.insert(0, r"Tools\LevelGen")
from slide import load_level

ROOT = r"D:\Documents\Gamedev\Projects\EscapeFromLabyrinth"
TILES = os.path.join(ROOT, r"Assets\_Game\GameAssets\Sprites\Tiles")
SRC = r"D:\AppData_New\Local\Temp\opencode\tilepng"
OUT = os.path.join(ROOT, "itch_page")

name_guid = {}
for d, _, fs in os.walk(TILES):
    for fn in fs:
        if fn.endswith('.asset.meta'):
            t = open(os.path.join(d, fn), encoding='utf-8', errors='replace').read(200)
            m = re.search(r'guid: (\w+)', t)
            if m: name_guid[m.group(1)] = fn[:-len('.asset.meta')]

def read_png(path):
    d = open(path, 'rb').read()
    pos = 8; w = h = 0; idat = b''
    while pos < len(d):
        ln = struct.unpack_from('>I', d, pos)[0]
        tag = d[pos+4:pos+8]
        if tag == b'IHDR': w, h = struct.unpack_from('>II', d[pos+8:])
        elif tag == b'IDAT': idat += d[pos+8:pos+8+ln]
        elif tag == b'IEND': break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    stride = w*4
    out = bytearray(w*h*4); prev = bytearray(stride); p = 0
    for y in range(h):
        f = raw[p]; p += 1
        line = bytearray(raw[p:p+stride]); p += stride
        if f == 1:
            for i in range(stride): line[i] = (line[i] + (line[i-4] if i>=4 else 0)) & 0xFF
        elif f == 2:
            for i in range(stride): line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride): line[i] = (line[i] + ((line[i-4] if i>=4 else 0) + prev[i])//2) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i-4] if i>=4 else 0; b = prev[i]; c = prev[i-4] if i>=4 else 0
                pp = a+b-c; pa=abs(pp-a); pb=abs(pp-b); pc=abs(pp-c)
                pr = a if (pa<=pb and pa<=pc) else (b if pb<=pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y*stride:(y+1)*stride] = line
        prev = line
    return w, h, bytes(out)

def scene_tilemaps(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    blocks = re.split(r'(?m)^--- !u!(\d+) &(-?\d+)[ \t]*\r?\n', raw)
    name, out = {}, {}
    for i in range(1, len(blocks), 3):
        if blocks[i] == '1':
            m = re.search(r'^  m_Name: (.*)$', blocks[i+2], re.M)
            name[blocks[i+1]] = m.group(1) if m else '?'
    for i in range(1, len(blocks), 3):
        c, b = blocks[i], blocks[i+2]
        if c != '1839735485': continue
        go = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b).group(1)
        nm = name.get(go, '?')
        if nm not in ('Ground','Walls','Background'): continue
        assets = [m.group(2) for m in re.finditer(r'm_Data: \{fileID: (-?\d+), guid: (\w+), type: 2\}', b)]
        cells = {}
        for m in re.finditer(r'first: \{x: (-?\d+), y: (-?\d+), z: 0\}\s*\n\s*second:\s*\n\s*serializedVersion: 2\s*\n\s*m_TileIndex: (\d+)', b):
            ai = int(m.group(3))
            cells[(int(m.group(1)), int(m.group(2)))] = name_guid.get(assets[ai], '?') if ai < len(assets) else '?'
        out[nm] = cells
    return out

def blit(img, W, H, sw, sh, src, px, py):
    for y in range(sh):
        di = ((py+y)*W + px)*4
        si = y*sw*4
        for x in range(sw):
            a = src[si+x*4+3]
            if a > 0:
                img[di+x*4:di+x*4+3] = src[si+x*4:si+x*4+3]

# ---------- board source texture (Level_2_3) ----------
b = load_level(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', 'Level_2_3.unity'))
sol = b.solve()
tm = scene_tilemaps(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', 'Level_2_3.unity'))
gx = sorted(set(x for (x, y) in tm['Ground'])); gy = sorted(set(y for (x, y) in tm['Ground']))
MARGIN = 16
sx0 = gx[0]*16 - MARGIN; sy_top = (gy[-1]+1)*16 + MARGIN
SW = (gx[-1]+1)*16 - sx0 + MARGIN
SH = sy_top - (gy[0]*16 - MARGIN)
sy0 = gy[0]*16 - MARGIN
tex = bytearray(b'\x00' * (SW*SH*4))
for layer in ('Background','Ground','Walls'):
    for (x, y), t in sorted(tm.get(layer, {}).items()):
        p = os.path.join(SRC, t + '.png')
        if not os.path.exists(p): continue
        tw, th, rgba = read_png(p)
        blit(tex, SW, SH, tw, th, rgba, (x*16 - sx0), (sy_top - (y+1)*16))
# board center inside the texture
bcx = (gx[0]*16 + (gx[-1]+1)*16)/2.0 - sx0
bcy = ((gy[-1]+1)*16 + gy[0]*16)/2.0 - sy0
print('texture', SW, SH, 'board center', bcx, bcy)

# ---------- projection ----------
W, H = 630, 500
canvas = bytearray(b'\x0A\x0E\x14\xFF' * (W*H))
theta = math.radians(55.0)
sinT, cosT = math.sin(theta), math.cos(theta)
D = 739.0
f = 2730.0
pcx, pcy = 300.0, 300.0

def project(u, v):
    depth = D + v*sinT
    return f*u/depth + pcx, pcy - f*v*cosT/depth

def unproject(px, py):
    X = px - pcx
    s = pcy - py
    v = s*D/(f*cosT - s*sinT)
    depth = D + v*sinT
    return X*depth/f, v

half_v = (gy[-1] - gy[0] + 2)/2.0 * 16   # board px half-height (incl. margin)

for py in range(H):
    for px in range(W):
        u, v = unproject(px, py)
        tu = bcx + u; tv = bcy - v
        if 0 <= tu < SW-1 and 0 <= tv < SH-1:
            k = max(0.0, min(1.0, (v/half_v + 1)/2))
            shade = 1.0 - 0.30*k
            si = (int(tv)*SW + int(tu))*4
            di = (py*W + px)*4
            canvas[di] = min(255, int(tex[si]*shade))
            canvas[di+1] = min(255, int(tex[si+1]*shade))
            canvas[di+2] = min(255, int(tex[si+2]*shade))

# ---------- glowing trail: real solution (last slides) ----------
def local_of(cell):
    return (cell[0] + 0.5 - (gx[0] + gx[-1] + 1)/2.0)*16, ((gy[-1] + gy[0] + 1)/2.0 - (cell[1] + 0.5))*16

path = [local_of(c) for c in sol['path'][-6:]]     # 5 slides -> finish
print('trail local:', path)

def add_glow(cx, cy, radius, color, intensity):
    for dy in range(-radius, radius+1):
        yy = cy + dy
        if yy < 0 or yy >= H: continue
        for dx in range(-radius, radius+1):
            xx = cx + dx
            if xx < 0 or xx >= W: continue
            d2 = dx*dx + dy*dy
            if d2 > radius*radius: continue
            fall = 1.0 - math.sqrt(d2)/radius
            a = fall*fall*intensity
            di = (yy*W + xx)*4
            r = canvas[di] + color[0]*a
            g = canvas[di+1] + color[1]*a
            bl = canvas[di+2] + color[2]*a
            canvas[di] = min(255, int(r)); canvas[di+1] = min(255, int(g)); canvas[di+2] = min(255, int(bl))

CYAN = (70, 255, 255)
GREEN = (70, 255, 156)

def draw_seg(ax, av, bx, bv, core):
    n = int(max(abs(bx-ax), abs(bv-av)) * 2.2)
    for t in range(n+1):
        u = ax + (bx-ax)*t/n
        v = av + (bv-av)*t/n
        sx, sy = project(u, v)
        depth = D + v*sinT
        scale = f/depth/2.84
        add_glow(int(sx), int(sy), max(6, int(26*scale*0.5)), CYAN, 0.30)
        if core:
            n2 = n*2
            for t2 in range(n2+1):
                u2 = ax + (bx-ax)*t2/n2
                v2 = av + (bv-av)*t2/n2
                sx2, sy2 = project(u2, v2)
                sc2 = (D + v2*sinT)
                add_glow(int(sx2), int(sy2), max(2, int(7*(f/sc2)/2.84)), (205, 255, 255), 0.9)

for i in range(len(path)-1):
    draw_seg(path[i][0], path[i][1], path[i+1][0], path[i+1][1], core=False)
for i in range(len(path)-1):
    draw_seg(path[i][0], path[i][1], path[i+1][0], path[i+1][1], core=True)

# finish pad at the end
fx, fv = path[-1]
sx, sy = project(fx, fv)
depth = D + fv*sinT
pad_r = max(6, int(11 * (f/depth)/2.84))
add_glow(int(sx), int(sy), pad_r*3, GREEN, 0.5)
pr = pad_r
for dy in range(-pr, pr+1):
    for dx in range(-pr, pr+1):
        xx = int(sx)+dx; yy = int(sy)+dy
        if not (0 <= xx < W and 0 <= yy < H): continue
        di = (yy*W + xx)*4
        if abs(dx) >= pr-1 or abs(dy) >= pr-1:
            canvas[di] = GREEN[0]; canvas[di+1] = GREEN[1]; canvas[di+2] = GREEN[2]

# player ball at the trail start (big, hero shot)
bx, bv = path[0]
sx, sy = project(bx, bv)
ball_r = 60
add_glow(int(sx), int(sy), int(ball_r*2.3), CYAN, 0.55)
add_glow(int(sx), int(sy), int(ball_r*1.5), (120, 255, 255), 0.9)
for dy in range(-ball_r, ball_r+1):
    for dx in range(-ball_r, ball_r+1):
        d2 = dx*dx + dy*dy
        if d2 > ball_r*ball_r: continue
        xx = int(sx)+dx; yy = int(sy)+dy
        if not (0 <= xx < W and 0 <= yy < H): continue
        d = math.sqrt(d2)/ball_r
        di = (yy*W + xx)*4
        if d > 0.82:
            k = (d-0.82)/0.18
            canvas[di] = int(30 + 40*(1-k)); canvas[di+1] = int(200 + 55*(1-k)); canvas[di+2] = 255
        elif d > 0.45:
            t = (d-0.45)/0.37
            canvas[di] = int(255 - 135*t); canvas[di+1] = int(255 - 30*t); canvas[di+2] = 255
        else:
            canvas[di] = 255; canvas[di+1] = 255; canvas[di+2] = int(230 + 25*(1 - d/0.45))

# vignette
for py in range(H):
    for px in range(W):
        dx = (px - W/2)/(W/2); dy = (py - H/2)/(H/2)
        d = math.sqrt(dx*dx + dy*dy)
        if d > 0.78:
            k = min(1.0, (d-0.78)/0.5)
            di = (py*W + px)*4
            m = 1 - k*0.5
            canvas[di] = int(canvas[di]*m); canvas[di+1] = int(canvas[di+1]*m); canvas[di+2] = int(canvas[di+2]*m)

def write_png(path, w, h, rgba):
    def chunk(tag, payload):
        c = struct.pack('>I', len(payload)) + tag + payload
        return c + struct.pack('>I', zlib.crc32(tag + payload) & 0xffffffff)
    raw = b''.join(b'\x00' + rgba[y*w*4:(y+1)*w*4] for y in range(h))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw))
        + chunk(b'IEND', b''))

write_png(os.path.join(OUT, 'cover_base.png'), W, H, bytes(canvas))
print('saved')
