"""Recolor all tile .aseprite files to the cover-art (banner) palette.

The gameplay tiles use a tiny 15-color set (copper/dark-green PCB look).
This script remaps every opaque pixel color to the banner palette:

  copper lines/bodies  -> bright green blocks (#22a870)
  black chip bodies    -> deep green-black blocks
  board background     -> darker banner floor
  blue/red accents     -> teal / danger red

Run:  python repalette.py            # rewrite tiles in place
      python repalette.py --preview  # export before/after montage to %TEMP%
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ase import Sprite, save_png

REM = {
    (184, 115, 51): (34, 168, 112),    # copper -> banner wall green
    (0, 0, 0): (4, 12, 9),             # black chip bodies -> deep block
    (10, 14, 20): (8, 12, 16),         # near-black detail -> page bg
    (6, 46, 24): (12, 24, 20),         # board bg -> banner floor
    (49, 49, 49): (26, 92, 62),        # gray frame accents -> green frame
    (10, 10, 10): (4, 8, 7),
    (2, 94, 160): (14, 110, 94),       # blue resistors -> teal
    (160, 31, 2): (179, 34, 29),       # red resistors -> danger red
    (103, 103, 103): (84, 104, 94),
    (139, 139, 139): (118, 138, 128),
    (144, 144, 144): (126, 146, 136),
    (41, 85, 113): (20, 90, 72),       # steel blue -> deep teal green
    (129, 44, 35): (110, 26, 22),      # dark red -> deep danger red
    (255, 23, 0): (255, 70, 70),       # bright red -> banner hazard red
}

FLOOR = (12, 24, 20, 255)
GRID = (26, 58, 46, 255)


def redraw_floor(cel):
    """path-ground: banner-style floor tile with a subtle edge grid."""
    w, h = cel.w, cel.h
    px = []
    for y in range(h):
        for x in range(w):
            if y == 0 or x == 0:
                px.append(GRID)
            else:
                px.append(FLOOR)
    cel.pixels = px

KEY = lambda c: (c[0], c[1], c[2], c[3])


def remap(sp, name=''):
    changed = False
    for cel in sp.iterate_cels():
        if cel.compressed is None:
            continue
        if name == 'path-ground' and cel.w == 16 and cel.h == 16:
            redraw_floor(cel)
            changed = True
            continue
        if sp.depth == 32:
            px = []
            for p in cel.pixels:
                k = (p[0], p[1], p[2])
                if p[3] != 0 and k in REM:
                    r, g, b = REM[k]
                    px.append((r, g, b, p[3]))
                    changed = True
                else:
                    px.append(p)
            cel.pixels = px
        else:
            # indexed: remap through the palette chunk is not supported yet
            pass
    return changed


def main():
    preview = '--preview' in sys.argv
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), 'Assets', '_Game', 'GameAssets', 'Sprites')
    files = glob.glob(os.path.join(base, 'Tiles', '**', '*.aseprite'), recursive=True)
    print(len(files), 'tile files')
    if preview:
        from PIL import Image
        rows = []
        for p in files:
            sp = Sprite.load(p)
            if not any(c.pixels and any(p[3] for p in c.pixels) for c in sp.iterate_cels()):
                continue
            from PIL import Image as _Im
            def render(s):
                img = _Im.new('RGBA', (s.w, s.h), (0, 0, 0, 0))
                img.putdata([tuple(p) for p in s.frames[0].cels()[0].pixels])
                return img
            before = render(sp)
            remap(sp)
            after = render(sp)
            rows.append((os.path.basename(p)[:-9], before, after))
        rows.sort()
        cell = 72
        sheet = Image.new('RGBA', (cell * 2 * 10, ((len(rows) + 9) // 10) * (cell + 14)),
                          (40, 40, 48, 255))
        from PIL import ImageDraw
        d = ImageDraw.Draw(sheet)
        for i, (nm, b, a) in enumerate(rows):
            x = (i % 10) * cell * 2
            y = (i // 10) * (cell + 14)
            for j, im in enumerate((b, a)):
                t = im.resize((cell - 8, cell - 8), Image.NEAREST)
                sheet.paste(t, (x + j * cell + 4, y + 4), t)
            d.text((x + 4, y + cell - 6), nm[:24], fill=(230, 230, 230, 255))
        out = os.path.join(os.environ['TEMP'], 'opencode', 'retex_preview.png')
        sheet.save(out)
        print('preview ->', out)
        return 0
    n = 0
    for p in files:
        sp = Sprite.load(p)
        if remap(sp, os.path.basename(p)[:-9]):
            tmp = p + '.new'
            sp.save(tmp)
            os.replace(tmp, p)
            n += 1
    print('recolored', n, 'files')
    return 0


if __name__ == '__main__':
    sys.exit(main())
