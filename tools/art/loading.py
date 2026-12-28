#!/usr/bin/env python3
"""Paints the loading screen: art/loading/screen.png, from the player's file.

usage: loading.py
"""
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
import orig  # noqa: E402
from common import rgb  # noqa: E402
from own import ramp  # noqa: E402

W, H = 256, 192


def main():
    data = orig.Disk().read('IKS')[128:]
    ink = [[data[(y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 | x >> 3] >> (7 - (x & 7)) & 1 for x in range(W)] for y in range(H)]
    attr = [[data[6144 + (y >> 3) * 32 + (x >> 3)] for x in range(W)] for y in range(H)]

    def lit(x, y):
        """Whether the pixel is not black."""
        if not (0 <= x < W and 0 <= y < H):
            return False
        a = attr[y][x]
        return bool(a & 7 if ink[y][x] else a >> 3 & 7)

    def letter(x, y, colours, top, bottom):
        c = ramp(colours, (y - top) / (bottom - top))
        if not lit(x, y - 1) or not lit(x - 1, y):
            return tuple(v + (7 - v) * .55 for v in c)
        if not lit(x, y + 1) or not lit(x + 1, y):
            return tuple(v * .55 for v in c)
        return c

    out = [[(0, 0, 0)] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if not lit(x, y):
                glow = math.hypot((x - 126) / 1.7, y - 46)
                c = ramp([(3, 0, 0), (2, 0, 0), (1, 0, 1), (0, 0, 1), (0, 0, 0)], glow / 74)
                if 28 < y < 66 and lit(x - 2, y - 2):
                    c = (0, 0, 0)                               # the shadow of the big letters
            elif y < 24:
                c = letter(x, y, [(7, 7, 4), (7, 6, 1), (6, 4, 0)], 10, 22)
            elif y < 72:
                c = letter(x, y, [(7, 5, 0), (7, 2, 0), (6, 0, 0), (4, 0, 1)], 28, 64)
            elif y < 130:
                n = sum(lit(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9
                t = (y - 80) / 46 + (x - 64) / 500
                c = ramp([(7, 7, 7), (5, 6, 7), (4, 4, 6), (6, 6, 7), (3, 3, 5)], t)
                c = tuple(v * (.55 + .45 * n) for v in c)
            elif y < 146:
                c = (6, 3, 6) if x < 90 else (7, 7, 7)
            elif y < 170:
                c = letter(x, y, [(7, 1, 1), (6, 1, 2), (3, 2, 6), (1, 2, 7)], 152, 168)
            else:
                c = letter(x, y, [(7, 6, 7), (7, 3, 6), (4, 1, 5)], 170, 190)
            out[y][x] = tuple(min(7, max(0, int(v + .5))) for v in c)
    colours = sorted({c for r in out for c in r})
    index = {c: i for i, c in enumerate(colours)}
    im = Image.new('P', (W, H))
    pal = [v for c in colours for v in rgb(c)]
    im.putpalette(pal + [0] * (768 - len(pal)))
    im.putdata([index[c] for r in out for c in r])
    os.makedirs(os.path.join(ROOT, 'art', 'loading'), exist_ok=True)
    im.save(os.path.join(ROOT, 'art', 'loading', 'screen.png'))
    print(len(colours), 'colours')


if __name__ == '__main__':
    main()
