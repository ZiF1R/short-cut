"""Redraw entity sprites (Player, ShortCircuit, Finish) in the banner palette.

16x16 pixel art, 4 frames each, written over
Assets/_Game/GameAssets/Sprites/Entities/*.png (guids and animation
component settings stay untouched).

  Player        -> cyan "charge" orb (banner CHARGE color), pulsing
  ShortCircuit  -> bright red hazard spark (banner HAZARD color)
  Finish        -> green glowing finish pad (banner FINISH color)
"""
import math
import os

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'Assets', '_Game', 'GameAssets', 'Sprites', 'Entities')

SIZE = 16


def canvas():
    return Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))


def put(px, x, y, c):
    if 0 <= x < SIZE and 0 <= y < SIZE:
        px[x, y] = c


def orb_stops(d, stops):
    """Color for a normalized radius d (0..1) from a sorted stop list."""
    for r, c in stops:
        if d <= r:
            return c
    return None


def draw_orb(px, cx, cy, r, stops):
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.sqrt(dx * dx + dy * dy) / r
            c = orb_stops(d, stops)
            if c:
                put(px, x, y, c)


def player_frames():
    """Cyan charge orb; frame pulses the white core and bright ring."""
    base = [
        (0.30, (160, 255, 255, 255)),  # inner glow
        (0.62, (90, 235, 250, 255)),   # bright cyan
        (0.82, (30, 140, 170, 255)),   # teal body
        (0.97, (16, 74, 92, 255)),     # dark rim
        (1.00, (0, 0, 0, 0)),
    ]
    core_r = (0.22, 0.30, 0.26, 0.34)
    frames = []
    for f in range(4):
        img = canvas()
        px = img.load()
        rr = r = 7.2
        # subtle breathing: even frames slightly larger
        if f % 2:
            rr = 7.6
        draw_orb(px, 8, 8, rr, base)
        cr = core_r[f] * rr
        for y in range(SIZE):
            for x in range(SIZE):
                d = math.sqrt((x + 0.5 - 8) ** 2 + (y + 0.5 - 8) ** 2) / cr
                if d <= 0.62:
                    put(px, x, y, (255, 255, 255, 255))
                elif d <= 1.0:
                    put(px, x, y, (200, 255, 255, 255))
        frames.append(img)
    return frames


def hazard_frames():
    """Red short-circuit spark: hot core, flicking sparks on frames 3-4."""
    body = [
        (0.50, (255, 70, 70, 255)),
        (0.75, (160, 24, 24, 255)),
        (0.95, (70, 10, 10, 255)),
        (1.00, (0, 0, 0, 0)),
    ]
    sparks = [
        [],
        [],
        [(2, 4), (12, 11), (10, 2)],
        [(3, 11), (13, 3), (7, 2), (12, 13)],
    ]
    core_r = (0.30, 0.24, 0.30, 0.22)
    frames = []
    for f in range(4):
        img = canvas()
        px = img.load()
        rr = 7.4 if f % 2 == 0 else 7.0
        draw_orb(px, 8, 8, rr, body)
        cr = core_r[f] * rr
        for y in range(SIZE):
            for x in range(SIZE):
                d = math.sqrt((x + 0.5 - 8) ** 2 + (y + 0.5 - 8) ** 2) / cr
                if d <= 0.55:
                    put(px, x, y, (255, 200, 140, 255))
                elif d <= 1.0:
                    put(px, x, y, (255, 120, 80, 255))
        for (sx, sy) in sparks[f]:
            put(px, sx, sy, (255, 70, 70, 255))
            put(px, sx, sy + 1, (160, 24, 24, 255))
        frames.append(img)
    return frames


def finish_frames():
    """Green pad: dark plate, bright green frame, pulsing plus/diamond."""
    FRAME_C = (70, 255, 156, 255)
    DIM_C = (24, 120, 76, 255)
    PLATE = (8, 30, 22, 255)
    GLOW = (140, 255, 196, 255)
    frames = []
    for f in range(4):
        img = canvas()
        px = img.load()
        # plate 14x14 with 1px inset
        for y in range(1, 15):
            for x in range(1, 15):
                edge = x in (1, 14) or y in (1, 14)
                edge = x == 1 or x == 14 or y == 1 or y == 14
                put(px, x, y, FRAME_C if edge else PLATE)
        # corner accents
        for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
            put(px, cx, cy, DIM_C)
            put(px, cx + 1, cy, DIM_C)
            put(px, cx, cy + 1, DIM_C)
        # center plus/diamond animates: size per frame
        half = (1, 2, 3, 2)[f]
        for i in range(-half, half + 1):
            put(px, 8 + i, 8, GLOW if abs(i) < half else FRAME_C)
            put(px, 8, 8 + i, GLOW if abs(i) < half else FRAME_C)
        # bright center pixel
        put(px, 8, 8, (220, 255, 235, 255))
        frames.append(img)
    return frames


def main():
    sets = {
        'Player': player_frames(),
        'ShortCircuit': hazard_frames(),
        'Finish': finish_frames(),
    }
    for name, frames in sets.items():
        for i, img in enumerate(frames, 1):
            p = os.path.join(OUT, '%s_%d.png' % (name, i))
            img.save(p)
            print('saved', p)


if __name__ == '__main__':
    main()
