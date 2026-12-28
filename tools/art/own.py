#!/usr/bin/env python3
"""Draws the two pictures that have nothing of the original: data/title.png behind the title
and the table, and data/sky.png behind the flight. Indexes 0 to 31 are the common colours.

usage: own.py
"""
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
from common import COMMON, rgb  # noqa: E402

W, H = 256, 192


def ramp(colours, t):
    t = min(.9999, max(0, t)) * (len(colours) - 1)
    a, b, k = colours[int(t)], colours[int(t) + 1], t - int(t)
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def ridge(x, seed, high):
    """The height of a row of hills."""
    v = sum(math.sin(x * f + seed * k) / k for k, f in ((1, .021), (2, .047), (3, .093), (5, .21)))
    return high * (1 + v * .45)


def title(x, y):
    """The sun sets behind hills and a gate."""
    far = math.hypot(x - 128, y - 104)
    c = ramp([(0, 0, 1), (1, 0, 2), (2, 0, 2), (3, 0, 2), (5, 1, 1)], y / 150)
    if far < 66:
        c = (4, 0, 0) if far > 64 else ramp([(5, 0, 0), (5, 1, 0), (5, 2, 0)], (y - 40) / 110)
        if y > 98 and (y - 98) % 9 < (y - 90) / 11:             # bands of mist
            c = ramp([(2, 0, 2), (3, 0, 2)], (y - 90) / 40)
    elif far < 74:
        c = tuple(min(7, v + .5) for v in c)
    if y > 142 - ridge(x, 2.1, 9):
        c = (2, 0, 2)
    if y > 156 - ridge(x + 90, 4.4, 9):
        c = (1, 0, 1)
    gate = (abs(abs(x - 128) - 31 - (y - 92) * .035) < 3.2 and 92 <= y < 164) or \
        (92 <= y - abs(x - 128) ** 2 * -.0016 < 98 and abs(x - 128) < 49) or (106 <= y < 110 and abs(x - 128) < 40) or (abs(x - 128) < 3 and 97 <= y < 107)
    if gate:
        c = (1, 0, 0) if (x - 128) % 5 else (0, 0, 0)
    if y >= 164:
        c = ramp([(1, 0, 1), (0, 0, 1), (0, 0, 0)], (y - 164) / 26)
        if abs(x - 128) < 60 - (y - 164) and (y * 7 + x // 9) % 5 == 0:
            c = (4, 1, 0)
    return c


CLOUDS = [(40, 34, 30), (66, 40, 22), (22, 42, 20), (196, 28, 26), (222, 36, 32), (240, 42, 20), (120, 128, 26), (150, 134, 34), (98, 136, 20), (10, 140, 26),
          (236, 122, 22), (214, 130, 18), (130, 52, 14), (146, 56, 18)]


def sky(x, y):
    """Clouds over the sea."""
    if y >= 158:
        t = (y - 158) / 34
        c = ramp([(4, 6, 7), (2, 5, 6), (1, 4, 6), (0, 3, 5), (0, 2, 5)], t + .07 * math.sin(x * .09 + y * 1.7))
        if (x * 7 + y * y * 3) % 83 < 3:
            c = (6, 7, 7)
        return c
    c = ramp([(1, 2, 6), (1, 3, 7), (2, 4, 7), (3, 5, 7), (4, 6, 7), (6, 7, 7)], y / 158)
    best = None
    for cx, cy, r in CLOUDS:
        dx, dy = (x - cx) / r, (y - cy) / (r * .52)
        d = dx * dx + dy * dy
        if d < 1 and y < cy + r * .3:
            light = -dy * .7 - dx * .25 + .25
            best = light if best is None else max(best, light)
    if best is not None:
        c = ramp([(4, 5, 6), (5, 6, 7), (6, 6, 7), (7, 7, 7), (7, 7, 7)], best * .8 + .3)
    elif y > 150 and ridge(x, 7.7, 5) > 158 - y and 150 < x < 250:
        c = (2, 4, 4)
    return c


def main():
    for name, rule in (('title', title), ('sky', sky)):
        out = [[tuple(min(7, max(0, int(v + .5))) for v in rule(x, y)) for x in range(W)] for y in range(H)]
        colours = sorted({c for r in out for c in r})
        number = {c: 32 + i for i, c in enumerate(colours)}
        palette = [rgb(c) for c in COMMON + colours]
        im = Image.new('P', (W, H))
        im.putpalette([v for c in palette for v in c] + [0] * (768 - 3 * len(palette)))
        im.putdata([number[c] for r in out for c in r])
        im.save(os.path.join(ROOT, 'data', name + '.png'))
        print(name, len(colours), 'colours')


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    main()
