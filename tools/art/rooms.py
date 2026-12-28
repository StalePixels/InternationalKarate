#!/usr/bin/env python3
"""Paints the rooms: art/rooms/NAME.png, 256x192, from the player's file.

A pixel of the original has one of 15 colours, from the colours of its cell. A room has a
rule for each colour and place, which gives a colour of the Next. A chequered area becomes
the tone that it stands for. The floor, the panel at the top and all shades are this
program's own. The judge is part of each room.

Indexes 0 to 31 are the common colours, 32 to 226 those of the room.

usage: rooms.py            and a sheet in build/art/rooms.png
"""
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
import orig  # noqa: E402
from common import COMMON, PANEL, PANEL_EDGE, PANEL_LIGHT, rgb  # noqa: E402
from shapes import room  # noqa: E402

W, H = 256, 192
NAMES = ['egypt', 'japan', 'sydney', 'rio', 'newyork']
PLACE = {'egypt': (1, 0), 'japan': (1, 1), 'sydney': (2, 0), 'rio': (2, 1), 'newyork': (2, 2)}
JUDGE = 0xA301
JUDGE_CELLS = [(12, 28)] + [(13, c) for c in (27, 28, 29)] + [(r, c) for r in (14, 15, 16) for c in range(26, 31)]


def lerp(a, b, t):
    t = min(1, max(0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def ramp(colours, t):
    """The colour at t, from 0 to 1, along a list of colours."""
    t = min(.9999, max(0, t)) * (len(colours) - 1)
    return lerp(colours[int(t)], colours[int(t) + 1], t - int(t))


def mix(c, light):
    """Darker for less than 0, lighter for more."""
    return lerp(c, (7, 7, 7), light) if light > 0 else lerp(c, (0, 0, 0), -light)


def wave(x, y, a, b, c):
    """A smooth value from -1 to 1 that looks natural enough."""
    return (math.sin(x * a + math.sin(y * b) * 2) + math.sin(y * c + x * a * .37)) / 2


class Picture:
    """The original's pixels: ink, the colour of each pixel, and what is around it."""
    def __init__(self, name):
        pixels, colours = room(*PLACE[name])
        self.ink = [[0] * W for _ in range(H)]
        self.col = [['Y'] * W for _ in range(H)]
        for y in range(128):
            for x in range(W):
                v = pixels[(y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 | x >> 3] >> (7 - (x & 7)) & 1
                a = colours[(y >> 3) * 32 + (x >> 3)]
                c = 'KBRMGCYW'[a & 7 if v else a >> 3 & 7]
                self.ink[y][x] = v
                self.col[y][x] = c if a & 64 or c == 'K' else c.lower()

    def at(self, x, y):
        return self.col[min(127, max(0, y))][min(255, max(0, x))]

    def other(self, x, y):
        """Whether the pixel is part of a chequered area: most neighbours are not like it."""
        c = self.at(x, y)
        return sum(self.at(x + a, y + b) != c for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3

    def share(self, x, y, of, size=2):
        """How much of the place around has one of the colours `of`."""
        n = [self.at(x + a, y + b) in of for a in range(-size, size + 1) for b in range(-size, size + 1)]
        return sum(n) / len(n)

    def relief(self, x, y):
        """Light from the upper left on a bright area with dark lines."""
        if self.at(x, y) == 'K':
            return 0
        v = 0
        if 'K' in (self.at(x - 1, y), self.at(x, y - 1)):
            v += .3
        if 'K' in (self.at(x + 1, y), self.at(x, y + 1)):
            v -= .14
        return v


def slabs(x, y, colours, line, tall=9):
    """A floor of stones that are smaller far away."""
    t = (y - 120) / 72
    row, edge, h = 0, 120, 5
    while edge + h <= y:
        edge += h
        h += 3
        row += 1
    wide = 26 + row * 9
    at = (x - 128) * (1 + .0) / (.55 + t * .75) + 1000 + (row % 2) * 24
    if y == edge or int(at) % 48 == 0:
        return line
    v = ((int(at) // 48 * 7 + row * 5) % 5) / 4
    c = ramp(colours, .25 + t * .5 + (v - .5) * .3)
    if y == edge + 1:
        c = mix(c, .18)
    return c if wide else c


# ---- The rooms: each gives the colour of a pixel ----

SAND = [(4, 2, 1), (5, 3, 1), (6, 4, 1), (7, 5, 2), (7, 6, 3)]
STONE = [(2, 1, 1), (3, 2, 1), (5, 4, 2), (6, 5, 3), (7, 6, 4), (7, 7, 5)]


def egypt(p, x, y, c):
    if y >= 120:
        return slabs(x, y, [(4, 3, 2), (5, 4, 2), (6, 5, 3), (7, 6, 3)], (3, 2, 1))
    temple = 34 + (88 - y) * .28 < x < 214 - (104 - y) * .33 if y < 104 else 24 <= x < 216
    if c in 'Cc' or (c == 'W' and y < 26 and x < 40 and (x - 26) ** 2 + (y - 14) ** 2 < 130):
        far = math.hypot(x - 26, y - 14)
        if far < 11.4 and c == 'W':
            return (7, 7, 5) if far < 9 else (7, 7, 3)
        sky = ramp([(1, 3, 6), (2, 4, 7), (4, 5, 7), (6, 6, 6), (7, 6, 4)], y / 44)
        return lerp((7, 7, 5), sky, .45 + (far - 11) / 26)
    if x < 48 and y < 104 and not temple or (x < 40 and y < 62):
        if c in 'Gg':
            top = p.at(x, y - 1) not in 'Gg'
            under = p.at(x, y + 1) not in 'Gg'
            return (4, 6, 1) if top else (0, 2, 1) if under else (2, 5, 1) if (x * 3 + y * 2) % 7 < 4 else (1, 4, 1)
        if c in 'Bb':
            return ramp([(1, 4, 5), (0, 3, 5), (0, 2, 4)], (y - 64) / 15 + .15 * ((y * 5 + x // 9) % 3 - 1))
        if c in 'Ww':
            return (6, 7, 7)
        if c == 'K':
            if y > 90:
                return lerp((5, 3, 1), (3, 2, 1), p.share(x, y, 'K'))
            if 24 < x and y < 40:
                return (4, 3, 2)
            return (4, 2, 1) if p.at(x - 1, y) != 'K' else (2, 1, 0) if p.at(x + 1, y) != 'K' or p.at(x + 2, y) != 'K' else (3, 1, 0)
        return ramp(SAND[::-1], .1 + (y - 30) / 90 + .08 * wave(x, y, .09, .2, .3))
    if x > 184 and not temple:
        if c in 'Yy' or (c == 'K' and y > 104) or (y > 60 and p.other(x, y)):
            k = p.share(x, y, 'K')
            base = ramp(SAND[::-1], .12 + (y - 60) / 90 + .1 * wave(x, y, .06, .15, .35))
            return lerp(base, (4, 3, 1), k * 1.1)
        if c == 'K':
            return lerp((4, 2, 1), (2, 1, 1), p.share(x, y, 'K'))
        tone = .8 if c == 'W' else .5
        tone += p.relief(x, y) * .7 - (.12 if x > 236 else 0)
        return ramp([(2, 1, 1), (4, 2, 1), (5, 4, 2), (6, 5, 3), (7, 6, 4), (7, 7, 5)], tone)
    if c in 'yY' or (p.share(x, y, 'yY') > .2 and c == 'K'):       # the slopes beside the stairs
        k = p.share(x, y, 'K')
        brick = (y % 6 == 0) or ((x + (y // 6 % 2) * 5) % 10 == 0)
        return mix(ramp([(6, 4, 1), (4, 3, 1), (2, 1, 0)], k), -.22 if brick else 0)
    if y < 13 and c == 'K' and 66 <= x <= 173:                      # the signs on the wall
        return [(1, 1, 5), (5, 1, 0), (0, 3, 2), (4, 2, 0)][(x - 66) // 14 % 4]
    if c == 'K':
        big = p.share(x, y, 'K', 3)
        if y < 80 and (x < 66 or x > 172) and big > .6:
            return ramp([(1, 0, 1), (1, 1, 1), (2, 1, 1)], y / 80 + (.25 if y % 9 == 0 else 0))
        if 14 < y < 40 and 64 <= x < 176 and p.other(x, y) and p.at(x + 1, y + 1) == 'K' == p.at(x - 1, y - 1):
            return (1, 2, 5)                                        # the cloth of the statues
        return (3, 2, 1) if big < .45 else (2, 1, 1)
    if 14 < y < 40 and 64 <= x < 176 and p.other(x, y):
        return (6, 5, 1)
    tone = {'W': .84, 'w': .58}.get(c, .6)
    if y >= 72:
        step = [72, 80, 88, 97, 104, 120]
        n = max(i for i, s in enumerate(step) if y >= s)
        tone = .92 - n * .1 - (y - step[n]) / (step[min(5, n + 1)] - step[n] + 1) * .16
    elif 64 <= x < 176 and c == 'W':
        inside = any(p.at(x - i, y) == 'K' for i in range(1, 12)) and any(p.at(x + i, y) == 'K' for i in range(1, 12))
        tone = .9 if inside else .7 - y / 500
    return ramp(STONE, tone + p.relief(x, y) * .5)


def grass(x, y, colours):
    t = .5 + .3 * wave(x, y * 3, .11, .2, .16)
    if (x * 7 + y * 13 + (x * y) % 11) % 23 == 0:
        t += .35
    return ramp(colours, t)


def japan(p, x, y, c):
    GREEN = [(0, 2, 1), (1, 3, 1), (2, 4, 1), (3, 5, 1), (5, 6, 2)]
    if y >= 126:
        # a floor of mats, with their edges
        t = (y - 126) / 66
        at = (x - 128) / (.6 + t * .7) + 1000
        if int(at) % 60 < 2 or y in (127, 143, 166):
            return (1, 2, 1)
        return ramp([(4, 4, 1), (5, 5, 2), (6, 6, 3)], .2 + t * .6 + (.12 if (int(at) % 2) else 0) - (.1 if int(at) % 60 > 56 else 0))
    if c in 'Rr' and y < 34:
        far = math.hypot(x - 19.5, y - 19)
        return (7, 2, 0) if y < 13 else (7, 1, 1) if y < 24 or far < 5 else (6, 0, 1)
    if c in 'Rr':
        return (6, 1, 0) if p.at(x - 1, y) in 'Rr' else (7, 3, 1)
    if c == 'Y' and y < 40:
        return (7, 5, 3) if p.at(x, y - 1) == 'Y' else (7, 6, 5)
    pagoda = 174 <= x < 226 and y >= 15
    wisteria = 104 < x < 192 and y < 72
    if c in 'Bb':
        if wisteria or (y < 72 and x > 144 and x < 192):
            k = p.share(x, y, 'B', 1)
            return ramp([(7, 5, 6), (7, 3, 5), (6, 2, 4), (4, 1, 3)], k if p.at(x, y - 1) == 'B' else k - .35)
        if x > 236 or (215 < x and y < 48):
            return (1, 4, 1)
        if y < 40:
            return (2, 2, 4)
        if 84 < x < 116:
            return (5, 2, 1) if y > 74 else (4, 1, 1)
        if 120 < x < 140:
            return (5, 1, 1) if y < 90 else (2, 1, 1)
        return (5, 0, 1) if y > 100 else (2, 0, 3) if x < 65 else (4, 1, 0)
    if c in 'Mm':
        return (7, 2, 5) if (x + y) % 3 else (7, 5, 6)
    green = p.share(x, y, 'Gg', 2)
    if c in 'Gg' or (c == 'K' and green > .22):
        if y < 34 and x > 100 or x > 212 and y < 104 or (x < 42 and 78 < y < 106):   # leaves
            k = p.share(x, y, 'K', 1)
            t = 1 - k + (.3 if p.at(x - 1, y - 1) not in 'GgK' else 0) - (.2 if p.at(x + 2, y + 2) not in 'GgK' else 0)
            return ramp([(0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 5, 1), (4, 6, 2)], t)
        if y < 64 and x < 40:
            return (1, 4, 1) if (x + y) % 3 else (3, 5, 1)
        k = p.share(x, y, 'K', 1)
        return mix(grass(x, y, GREEN), (.5 - k) * .5)
    if c in 'Yy' or (c == 'K' and p.share(x, y, 'yY', 1) > .3):
        k = p.share(x, y, 'K', 1)
        if y > 100:
            return ramp([(6, 5, 2), (5, 4, 1), (3, 2, 1), (2, 1, 0)], k)
        return ramp([(6, 4, 2), (4, 2, 1), (2, 1, 0)], k + (.2 if p.at(x + 1, y) not in 'yYK' else 0))
    if c in 'Cc':
        t = (y - 72) / 46 + .06 * ((y * 3 + x // 21) % 3 - 1)
        return ramp([(5, 6, 6), (3, 5, 6), (2, 4, 6), (1, 3, 5)], t)
    if pagoda:
        roof = 36 <= y < 53 or 65 <= y < 76
        if c == 'K':
            if y < 36:
                return (3, 1, 0) if p.at(x - 1, y) == 'K' else (5, 3, 1)
            if roof:
                return (0, 2, 2) if p.at(x, y - 1) == 'K' else (1, 4, 3)
            if y >= 97:
                return (3, 3, 3)
            return (3, 0, 0) if p.share(x, y, 'K', 1) < .75 else (1, 0, 0)
        if roof and 176 <= x < 222 and any(p.at(x - i, y) == 'K' for i in range(1, 7)) and any(p.at(x + i, y) == 'K' for i in range(1, 7)):
            return (3, 5, 4) if p.share(x, y, 'K', 1) > .25 else (2, 4, 4)
        if 53 <= y < 65 and 186 <= x < 212:
            return (7, 6, 4) if y < 60 else (6, 1, 0)
        if 76 <= y < 97 and 183 <= x < 224:
            return (7, 2, 0) if c == 'W' else (6, 4, 2)
        if y >= 97:
            return (6, 6, 5) if p.at(x, y - 1) == 'K' else (5, 5, 4)
        if y < 36 and p.share(x, y, 'K', 1) > .3:
            return (7, 5, 1)
    if c in 'w' and 47 <= x < 81:
        return (6, 1, 0) if p.at(x, y - 1) != 'K' else (7, 3, 1)
    if c == 'K':
        if y > 108:
            return (1, 1, 0) if x > 40 else (0, 2, 1)
        if 47 <= x < 88 and y > 100:
            return (3, 0, 0)
        if 124 < x < 160:
            return (3, 1, 1) if p.at(x - 1, y) == 'K' else (4, 2, 1)
        if y < 62 and x < 110:
            return (2, 2, 3) if p.at(x, y - 1) == 'K' else (3, 3, 4)
        if x < 52 and y < 78:
            return (2, 2, 3) if (x + y) % 2 else (3, 3, 3)
        return (2, 1, 1)
    if 124 < x < 160 and y > 71:
        return (6, 5, 4) if c == 'w' else (7, 7, 6)
    if c == 'w':
        return (6, 6, 5)
    if y < 62 and x < 110 and any(p.at(x + i, y) == 'K' for i in range(1, 9)) and any(p.at(x - i, y) == 'K' for i in range(1, 9)) \
            and any(p.at(x, y + i) == 'K' for i in range(1, 7)) and any(p.at(x, y - i) == 'K' for i in range(1, 7)):
        return (7, 7, 7)
    if y > 63 and x < 50 and p.share(x, y, 'K', 2) > .3:
        return (5, 4, 4)
    sky = ramp([(4, 4, 6), (5, 4, 6), (6, 5, 6), (7, 5, 5), (7, 6, 5), (7, 7, 5)], y / 72)
    return lerp((7, 6, 4), sky, .3 + math.hypot(x - 19, y - 19) / 60)


def sydney(p, x, y, c):
    if y >= 120:
        # boards of a landing stage
        t = (y - 120) / 72
        at = (x - 128) / (.5 + t * .9) + 1000
        n = int(at) // 22
        if y < 122:
            return (5, 4, 3)
        if int(at) % 22 == 0 or y == 122:
            return (2, 1, 1)
        if (n * 37 % 60 + 124 == y) or (n * 53 % 44 + 146 == y):
            return (2, 1, 1)
        return ramp([(4, 3, 2), (5, 3, 2), (5, 4, 3), (6, 5, 3)], .2 + t * .5 + ((n * 7) % 5 - 2) * .08 + (.14 if int(at) % 22 == 1 else 0))
    if y >= 80:
        if c in 'Bb':
            t = (y - 80) / 40 + .1 * (((x // 13 + y * 5) % 4) - 1.5) * (y / 100)
            return lerp(ramp([(2, 4, 6), (1, 3, 6), (0, 2, 5), (0, 2, 4)], t), (5, 6, 6), .35 if 224 < x < 250 and (y + x // 5) % 5 == 0 else 0)
        if c in 'Yy':
            return (7, 7, 3) if x > 200 else (6, 5, 1)
        if c in 'Rr':
            return (7, 1, 0)
        if x > 120:
            if c == 'K':
                return (1, 1, 2)
            return (7, 7, 7) if c == 'W' else (4, 6, 7) if 'b' in (p.at(x, y - 1), p.at(x, y + 1)) and x < 200 and y > 84 else (6, 6, 6)
        if c == 'K':
            return (2, 2, 3) if y < 84 else (1, 2, 3)
        return (6, 5, 4) if y < 86 else (5, 6, 6) if p.at(x, y + 1) in 'bB' else (5, 5, 4)
    opera = x < 120 and 38 < y and y > 38 + (0 if x < 97 else 22)
    if opera and c in 'KWwCc' and not (c in 'Cc' or (c == 'W' and y < 50 and (x < 30 or x > 80))):
        if x < 18 and y > 70 or (x < 16 and c == 'K' and y > 62 and x < 8):
            return (1, 2, 1) if c == 'K' else (5, 5, 5)
        if c == 'K':
            t = p.share(x, y, 'K', 3)
            if 26 < x < 66 and y > 57 or x > 96:
                return ramp([(5, 3, 2), (3, 2, 2), (2, 1, 2)], (y - 56) / 24)  # the glass of the front shells
            return ramp([(5, 5, 6), (4, 4, 5), (3, 3, 4)], t * .5 + (y - 40) / 80)
        edge = p.at(x + 1, y) == 'K' or p.at(x, y + 1) == 'K'
        return (6, 6, 5) if edge or c == 'w' else (7, 7, 7)
    if c in 'Gg':
        return (1, 4, 1) if p.at(x, y - 1) in 'Gg' and (x + y * 3) % 5 else (3, 5, 1)
    if c in 'y' and y > 60:
        return (5, 5, 1)
    if c == 'Y':
        far = math.hypot(x - 232.5, y - 16.5)
        return (7, 7, 4) if far < 5 else (7, 7, 2)
    # the branch
    if x < 76 and y < 42 and c == 'w' or (x < 76 and p.other(x, y) and y < 42 and abs(y - (34 - x * .42)) < 7):
        t = (y - (30 - x * .42)) / 9
        return ramp([(5, 4, 2), (4, 2, 1), (2, 1, 0)], t + .3)
    if c == 'K' and y < 80:
        under = 15 + x * .245                  # the lower edge of the bridge
        if x < 208 and y < under + 6 and (x < 170 or y < 62):
            deck = under - y
            rail = (x - 88) * .37
            if y < rail - 2 and x > 96:
                return (3, 3, 4) if (p.at(x - 1, y) != 'K' or p.at(x, y - 1) != 'K') else (2, 2, 3)
            beam = (int(x + deck * .5) % 18) in (0, 1)
            line = int(deck) % 13 in (0,)
            c2 = ramp([(3, 3, 5), (2, 2, 4), (2, 2, 3), (1, 1, 2)], deck / 40)
            return mix(c2, .16) if beam or line else c2
        if 195 < x < 240 and y > 50 and p.share(x, y, 'K', 2) > .7:
            return ramp([(4, 3, 3), (3, 2, 2), (2, 2, 2)], (x - 200) / 40)
        if x > 176 and y < 56:
            return (3, 3, 4) if p.at(x - 1, y) != 'K' else (2, 2, 3)
        if y > 48:
            return (1, 2, 3)
    if y > 46 and c in 'Ww' and x > 120:
        side = p.at(x + 1, y) == 'K'
        return ((6, 6, 5) if x // 9 % 2 else (6, 5, 4)) if c == 'W' and not side else (5, 5, 5) if not side else (4, 4, 5)
    if c in 'Ww':
        return (7, 7, 7) if p.at(x, y - 1) not in 'W' or p.at(x, y - 2) != 'W' else (6, 7, 7) if p.at(x, y + 1) == 'W' else (5, 6, 7)
    sky = ramp([(1, 3, 7), (2, 4, 7), (3, 5, 7), (4, 6, 7), (5, 6, 7)], y / 78)
    far = math.hypot(x - 232.5, y - 16.5)
    return lerp((6, 7, 7), sky, .3 + far / 22)


WALLS = [(7, 6, 5), (6, 6, 6), (7, 7, 5), (6, 5, 4), (7, 5, 4), (5, 6, 6)]


def rio(p, x, y, c):
    if c in 'yY':
        t = max(0, (y - 88) / 104)
        base = ramp([(7, 6, 4), (7, 6, 3), (6, 5, 2), (5, 4, 2)], t + .1 * wave(x, y, .05, .11, .23))
        if y > 120:
            n = (x * 31 + y * 57 + x * y % 13) % 97
            if n == 0:
                return mix(base, -.25)
            if (y + int(3 * math.sin(x * .11 + y * .3))) % 11 == 0:
                return mix(base, -.12)
        if any(p.at(x + a, y - b) in 'b' for a in (-2, 0, 2) for b in (1, 2)) and y < 122:
            return (5, 4, 2)
        return base
    if c in 'bB' and y >= 64:
        t = (y - 86) / 34
        near_sand = any(p.at(x, y + i) in 'y' and p.at(x, y + i + 3) in 'y' for i in (1, 2, 3)) or (x < 118 and any(p.at(x - i, y) == 'y' and p.at(x - i - 3, y) == 'y' for i in (1, 2, 3)))
        if near_sand and y > 88:
            return (6, 7, 7) if (x // 3 + y) % 4 else (4, 6, 6)
        return ramp([(1, 2, 5), (0, 3, 6), (1, 4, 6), (2, 5, 6), (3, 6, 6)], t + .1 * (((x // 11 + y * 3) % 4) - 1.5) if y >= 86 else 0)
    if y > 86 and c in 'w' and x > 90:
        return (7, 7, 7) if (x + y) % 3 else (5, 7, 7)
    if y < 34 and 74 < x < 100 and (c == 'K' or (p.share(x, y, 'K', 1) > .4 and 83 < x < 91)):
        return (7, 7, 6) if c != 'K' else (4, 4, 4) if p.at(x + 1, y) == 'K' else (3, 3, 4)
    town = x < 96 and y > 48 and (c in 'Ww' or p.share(x, y, 'Ww', 3) > .1 and p.share(x, y, 'mMgG', 2) == 0)
    if town:
        n = (x // 16 + (y // 34) * 2) % len(WALLS)
        if c == 'K':
            big = p.share(x, y, 'K', 1)
            return (1, 2, 4) if big < .9 else (1, 1, 2)
        wall = WALLS[n] if c == 'W' else mix(WALLS[(n + 2) % len(WALLS)], -.18)
        return mix(wall, -.12 if p.at(x + 2, y) == 'K' and p.at(x + 2, y + 3) == 'K' else 0)
    if x > 178 and y > 20 and (c in 'RrWw' or (p.share(x, y, 'RrWw', 2) > .3 and c in 'GgK')):
        light = p.share(x, y, 'Ww', 2)
        dark = p.share(x, y, 'gGK', 2)
        edge = p.at(x - 2, y) in 'Cc'
        t = .42 + light * .55 - dark * .45 + (.12 if edge else 0) + .08 * wave(x, y, .3, .21, .4)
        return ramp([(2, 1, 1), (3, 1, 1), (5, 2, 1), (6, 3, 2), (6, 5, 3), (7, 6, 5), (7, 7, 6)], t)
    green = p.share(x, y, 'gG', 2)
    purple = p.share(x, y, 'mM', 2)
    if c in 'gGmMK' and y > 28:
        k = p.share(x, y, 'K', 2)
        lit = (1 - k) * 1.5
        if purple > green or (green == 0 and y < 56 and x < 150):
            lit += .16 if p.at(x - 1, y - 2) in 'Cc' or p.at(x, y - 3) in 'Cc' else 0
            return ramp([(1, 1, 3), (2, 1, 4), (3, 2, 4), (4, 3, 5), (5, 4, 6)], lit)
        lit += .3 if p.at(x, y - 2) in 'Cc' else 0
        return ramp([(0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 4, 1), (3, 5, 2)], lit + .06 * wave(x, y, .5, .3, .4))
    return ramp([(1, 3, 7), (2, 4, 7), (3, 5, 7), (5, 6, 7), (6, 7, 7), (7, 7, 6)], y / 72 + .03 * wave(x, y, .04, .1, .2))


def newyork(p, x, y, c):
    if y >= 120 or (y > 104 and c == 'K' and x > 48 or y > 96 and x < 16 and c == 'K' or y > 111 and c == 'K'):
        if y < 124:
            edge = p.at(x, y - 1) != 'K' and y < 120
            return (1, 3, 1) if edge else (0, 2, 1) if (x * 5 + y * 3) % 7 < 4 else (0, 1, 1)
        return slabs(x, y, [(1, 1, 3), (2, 2, 3), (3, 3, 4), (4, 4, 5)], (1, 1, 2))
    lady = x < 55 and y > 15 and not (x > 38 and y < 40) and not (x > 40 and y > 70) and (c in 'Ww' or (
        c == 'K' and p.share(x, y, 'Ww', 2) > .16) or (c == 'K' and 16 < x < 40 and 14 < y < 40)) and not (x > 38 and 48 < y < 72 and x > 58 - (y - 48))
    if lady and not (x < 8):
        t = {'W': .82, 'w': .55, 'K': .2}.get(c, .4)
        if c == 'K':
            t = .26 if p.share(x, y, 'K', 1) < .7 else .1
        return ramp([(0, 1, 1), (0, 2, 2), (1, 3, 3), (2, 4, 4), (3, 6, 5), (5, 7, 6)], t + p.relief(x, y) * .3)
    if x < 18 and y < 17 and c in 'Yy':
        return (7, 7, 3) if p.share(x, y, 'Y', 1) > .6 else (7, 4, 0)
    if x < 18 and y < 17 and c == 'K' and y > 6:
        return (4, 2, 0) if y < 12 else (1, 3, 3)
    if y >= 80:
        if c in 'Bb':
            t = (y - 80) / 40
            glow = .3 if ((y * 7 + x // 6) % 9 == 0) else 0
            return lerp(ramp([(1, 1, 4), (0, 1, 3), (0, 0, 2)], t), (2, 3, 5), glow)
        return {'W': (6, 6, 5), 'w': (4, 4, 5), 'Y': (7, 6, 2), 'y': (6, 4, 1), 'G': (2, 5, 4), 'g': (1, 4, 3), 'R': (7, 1, 1)}.get(c, (1, 1, 3))
    if c in 'Rr':
        return (7, 1, 0)
    if 54 < x < 72 and y < 17 and c == 'W':
        return (7, 7, 6) if p.at(x - 1, y - 1) == 'W' else (6, 6, 7)
    haze = p.share(x, y, 'cC', 2)
    if c in 'Bb' or c in 'Cc' and (haze > .5 or p.other(x, y) and p.share(x, y, 'Bb', 2) > .25) or (x < 16 and c in 'cC'):
        t = y / 78 + haze * .16
        if c in 'Bb' and y < 34 and (x * 131 + y * 97 + x * y) % 211 == 0:
            return (6, 6, 7)
        moon = math.hypot(x - 63, y - 9)
        sky = ramp([(0, 0, 2), (0, 0, 3), (1, 1, 4), (2, 1, 4), (4, 2, 4), (6, 3, 3), (7, 4, 2)], t)
        return lerp((3, 3, 5), sky, .4 + moon / 24)
    if c == 'K':
        edge = p.at(x - 1, y) in 'BbCc'
        n = (x // 8 * 3 + y // 40) % 3
        base = [(0, 0, 1), (1, 1, 2), (0, 1, 2)][n]
        return (2, 2, 4) if edge else base
    if c in 'Cc':
        return (3, 5, 6) if (x // 5 + y) % 4 else (1, 3, 4)
    if c in 'Yy':
        return (7, 6, 2) if c == 'Y' or (x // 4 + y) % 3 else (5, 3, 1)
    if y > 76:
        return (7, 6, 4)
    return (7, 7, 5) if c == 'W' and (x // 6 + y) % 5 else (5, 5, 4)


# ---- The judge ----

def judge_ink():
    """The pixels of the judge, and where his cells are."""
    ink, cells = set(), set()
    for i, (row, column) in enumerate(JUDGE_CELLS):
        for y in range(8):
            for x in range(8):
                at = (column * 8 + x, row * 8 + y)
                cells.add(at)
                if orig.MEM[JUDGE + 8 * i + y] >> (7 - x) & 1:
                    ink.add(at)
    return ink, cells


def judge_paint(out):
    ink, cells = judge_ink()
    behind, todo = set(), [(x, y) for x, y in cells - ink if any(q not in cells for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))]
    while todo:
        p = todo.pop()
        if p in behind:
            continue
        behind.add(p)
        x, y = p
        todo += [q for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if q in cells and q not in ink and q not in behind]
    for y in range(98, 113):                                        # the face is open at the neck
        xs = [x for x in range(222, 234) if (x, y) in ink]
        behind -= {(x, y) for x in range(min(xs), max(xs) + 1)} if xs else set()
    for x, y in cells - behind:
        left, up = (x - 1, y) not in ink, (x, y - 1) not in ink
        if (x, y) in ink:
            if y < 100:
                c = (1, 1, 1) if y < 99 else (0, 0, 0)          # his cap
            elif y < 112 and 222 < x < 233:
                c = (2, 1, 0)                                   # lines of the face
            else:
                right = (x + 1, y) not in ink or (x, y + 1) not in ink
                c = (3, 0, 1) if right else (7, 2, 1) if left or up else (5, 0, 1)
        elif y < 113:
            c = (6, 4, 2) if x > 227 else (7, 5, 3)
        else:
            c = (7, 7, 6) if left or up else (6, 5, 5)
        out[y][x] = c


def panel(index):
    """The boards behind the scores, the names and the time, in common colours."""
    for left, top, right, bottom in ((0, 0, 56, 17), (199, 0, 255, 17), (108, 6, 147, 25)):
        for y in range(top, bottom + 1):
            for x in range(left, right + 1):
                edge = x in (left, right) and left <= x <= right and (x not in (0, 255)) or y == bottom or (y == top and top)
                corner = x in (left, right) and y in (top, bottom) and y
                if corner and x not in (0, 255):
                    continue
                index[y][x] = PANEL_EDGE if edge else PANEL_LIGHT if y == bottom - 1 else PANEL


def quantise(c):
    return tuple(min(7, max(0, int(v + .5))) for v in c)


def paint(name):
    p = Picture(name)
    rule = globals()[name]
    out = [[quantise(rule(p, x, y, p.at(x, y) if y < 128 else 'y')) for x in range(W)] for y in range(H)]
    judge_paint(out)
    colours = sorted({c for row in out for c in row})
    if len(colours) > 195:
        raise SystemExit('%s has %d colours' % (name, len(colours)))
    number = {c: 32 + i for i, c in enumerate(colours)}
    index = [[number[c] for c in row] for row in out]
    panel(index)
    palette = [rgb(c) for c in COMMON] + [rgb(c) for c in colours]
    palette += [(0, 0, 0)] * (256 - len(palette))
    palette[227] = (255, 0, 255)
    im = Image.new('P', (W, H))
    im.putpalette([v for c in palette for v in c])
    im.putdata([v for row in index for v in row])
    return im, len(colours)


def main():
    folder = os.path.join(ROOT, 'art', 'rooms')
    os.makedirs(folder, exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'build', 'art'), exist_ok=True)
    for name in sys.argv[1:] or NAMES:
        im, n = paint(name)
        im.save(os.path.join(folder, name + '.png'))
        im.convert('RGB').resize((1024, 768), 0).save(os.path.join(ROOT, 'build', 'art', name + '.png'))
        print(name, n, 'colours')


if __name__ == '__main__':
    main()
