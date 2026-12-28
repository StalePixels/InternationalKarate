#!/usr/bin/env python3
"""Paints the frames of the fighters: art/fighters/NN.png, from the player's file.

A picture has 16 colours. Both fighters have the same pictures, each with its own palette.
The original has dark clothes with bright folds, bright skin with a dark outline, and dots
on the ground for a shadow. This program finds those by rule. The tables below say what no
rule can tell: where the head and the belt are, and which places are open or closed.

usage: fighters.py         and a sheet in build/art/fighters.png
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from shapes import FRAMES, frame  # noqa: E402

LINE, HAIR, HAIR2, CLEAR, SKIN0, SKIN1, SKIN2, GI0, GI1, GI2, GI3, FOLD, BELT0, BELT1, BAND, SHADE = range(16)

# red, green and blue, 0 to 7
SKIN = [(4, 2, 1), (6, 4, 2), (7, 5, 3)]
RED = [(0, 0, 0), (0, 0, 1), (2, 1, 1), (7, 0, 7)] + SKIN + [
    (2, 0, 0), (4, 0, 0), (6, 0, 0), (7, 1, 1), (3, 0, 0), (0, 0, 0), (2, 2, 2), (7, 7, 6), (2, 2, 1)]
WHITE = [(0, 0, 0), (1, 0, 0), (3, 2, 0), (7, 0, 7)] + SKIN + [
    (2, 2, 3), (4, 4, 5), (6, 6, 6), (7, 7, 7), (3, 3, 4), (0, 0, 0), (2, 2, 2), (7, 0, 0), (2, 2, 1)]

# The head: left, top, right, bottom, and the way that it is turned. U stands up: its band is
# in the rows 2 and 3 of the box. The others give a line for the band: x0, y0, x1, y1.
HEAD = {
    0x00: (11, 0, 26, 12), 0x02: (4, 0, 18, 12), 0x03: (1, 0, 16, 12), 0x04: (5, 0, 21, 12), 0x05: (4, 0, 18, 12),
    0x06: (11, 0, 25, 11), 0x07: (11, 0, 26, 12), 0x08: (3, 0, 18, 11), 0x09: (11, 0, 26, 11), 0x0A: (5, 0, 20, 12),
    0x0B: (9, 0, 24, 12), 0x0C: (24, 0, 39, 12), 0x0D: (7, 0, 21, 12), 0x0E: (24, 0, 39, 12), 0x10: (1, 0, 16, 12),
    0x17: (13, 0, 25, 11), 0x1C: (12, 0, 28, 13), 0x1F: (11, 0, 26, 12), 0x21: (4, 0, 19, 12), 0x29: (7, 0, 22, 12),
    0x2A: (7, 0, 21, 12), 0x2B: (3, 0, 18, 12), 0x2C: (11, 0, 26, 12), 0x2D: (6, 0, 21, 12),
}
# A head that does not stand up: a box for the hair and the band.
HAIR_BOX = {0x11: [(3, 0, 20, 7)], 0x20: [(14, 0, 25, 8)], 0x25: [(6, 27, 19, 42)], 0x26: [(29, 22, 46, 32)],
            0x27: [(24, 0, 31, 16)], 0x28: [(1, 0, 17, 9)], 0x2E: [(25, 0, 36, 13)]}
# Boxes where paper is what is behind, although the lines close it.
GAP = {}
# Pixels that close an open outline.
WALL = {0x03: [(63, 16), (63, 17)], 0x0B: [(20, 11), (21, 11)], 0x0C: [(x, 11) for x in range(32, 38)], 0x29: [(20, 43)], 0x2A: [(28, 35)]}
# Boxes with open hands and feet: what has lines on all four sides is not behind.
HULL = {0x0F: [(0, 4, 26, 12), (26, 12, 47, 19), (52, 3, 80, 9)]}


def near(x, y):
    return ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


def inside(boxes, x, y):
    return any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes or ())


def lumps(points, least):
    """The parts that hang together, with a size, and a square of 3 by 3 somewhere."""
    keep, left = set(), set(points)
    while left:
        lump, todo = set(), [left.pop()]
        while todo:
            p = todo.pop()
            lump.add(p)
            for q in near(*p):
                if q in left:
                    left.discard(q)
                    todo.append(q)
        if len(lump) >= least and any(
                all((x + a, y + b) in lump for a in range(3) for b in range(3)) for x, y in lump):
            keep |= lump
    return keep


def blocks(points):
    """The points that are in a square of 2 by 2."""
    out = set()
    for x, y in points:
        b = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
        if b <= points:
            out |= b
    return out


def paint(n):
    g = frame(n)
    h, w = len(g), len(g[0])
    ink = {(x, y) for y in range(h) for x in range(w) if g[y][x]}
    paper = {(x, y) for y in range(h) for x in range(w)} - ink
    # The dots of the shadow: nothing beside them, in the last lines.
    dots = {(x, y) for x, y in ink if y >= h - 4 and not any(q in ink for q in near(x, y))}
    dots = {(x, y) for x, y in dots if (x + 2, y) in dots or (x - 2, y) in dots}
    ink -= dots
    paper |= dots
    behind, todo = set(), [(x, y) for x, y in paper if x in (0, w - 1) or y in (0, h - 1)]
    wall = set(WALL.get(n, ()))
    for x, y in paper:
        if inside(HULL.get(n), x, y) and any(q in ink for q in [(i, y) for i in range(x)]) and any((i, y) in ink for i in range(x + 1, w)) \
                and any((x, i) in ink for i in range(y)) and any((x, i) in ink for i in range(y + 1, h)):
            wall.add((x, y))
    todo = [p for p in todo if p not in wall]
    behind |= set(todo)
    while todo:
        for q in near(*todo.pop()):
            if q in paper and q not in behind and q not in wall:
                behind.add(q)
                todo.append(q)
    # A slit between two dark lines is a fold, not a way through.
    for ways in (((0, -1), (0, 1)), ((-1, 0), (1, 0))):
        slit = {(x, y) for x, y in behind if all((x + a, y + b) in ink for a, b in ways)}
        behind -= {(x, y) for x, y in slit if any((x + b, y + a) in slit for a, b in ways)}
    behind |= {p for p in paper if inside(GAP.get(n), *p)}
    paper -= behind
    head = HEAD.get(n)
    in_head = lambda x, y: bool(head) and head[0] <= x <= head[2] and head[1] <= y <= head[3]  # noqa: E731
    gi = lumps(blocks({p for p in ink if not in_head(*p) and not inside(HAIR_BOX.get(n), *p)}), 14)
    skin = blocks(paper)
    for p in list(paper - skin):
        if in_head(*p) or sum(q in skin for q in near(*p)) >= 2:
            skin.add(p)
    out = [[CLEAR] * w for _ in range(h)]
    for x, y in ink:
        out[y][x] = LINE
    for x, y in gi:
        up, down = (x - 1, y - 1), (x + 1, y + 1)
        c = GI2
        if up not in gi:
            c = GI3
        if down not in gi or (x + 1, y) not in gi:
            c = GI1
        if any(q in behind for q in ((x + 1, y), (x, y + 1))) or (x + 1 == w):
            c = GI0
        elif any(q in behind for q in ((x - 1, y), (x, y - 1))):
            c = GI1
        out[y][x] = c
    for x, y in paper - skin:
        out[y][x] = FOLD
    for x, y in skin:
        out[y][x] = SKIN2 if (x - 1, y) not in skin or (x, y - 1) not in skin else SKIN1
        if (x + 1, y) not in skin and (x, y + 1) not in skin:
            out[y][x] = SKIN0
    if head:
        left, top, right, bottom = head
        for y in range(top, bottom + 1):
            for x in range(left, min(right, w - 1) + 1):
                if (x, y) not in ink and (x, y) not in paper:
                    continue
                if y < top + 2:
                    out[y][x] = HAIR2 if y == top and (x + y) % 3 else HAIR
                elif y < top + 4:
                    out[y][x] = BAND
        for x, y in ink:                # the ends of the band
            if y <= top + 3 and (x < left + 4 if n != 0x1F else x > right - 4):
                out[y][x] = BAND
    for x, y in ink & {p for p in ink if inside(HAIR_BOX.get(n), *p)}:
        out[y][x] = HAIR
    for x, y in paper - skin:
        if inside(HAIR_BOX.get(n), x, y):
            out[y][x] = BAND
    # The belt: a dark line between two folds that go across.
    for x, y in ink:
        if all((x + i, y + j) in paper for i in (-1, 0, 1) for j in (-1, 1)) and not in_head(x, y) and not inside(HAIR_BOX.get(n), x, y):
            for j in (-1, 0, 1):
                out[y + j][x] = BELT0 if j else BELT1
    # The shadow is whole, between its first and its last dot in each line.
    for y in range(max(0, h - 4), h):
        xs = sorted(x for x, v in dots if v == y)
        for x in xs:
            for k in range(x, min(x + 3, w)):
                if out[y][k] == CLEAR and (k == x or k + 1 in xs or k in xs or k - 1 in xs):
                    out[y][k] = SHADE
    return out


def colour(c):
    return tuple(v * 255 // 7 for v in c)


def main():
    folder = os.path.join(ROOT, 'art', 'fighters')
    os.makedirs(folder, exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'build', 'art'), exist_ok=True)
    sheet = Image.new('RGB', (6 * 330, 6 * 204), (216, 180, 72))
    for i, n in enumerate(FRAMES):
        p = paint(n)
        h, w = len(p), len(p[0])
        im = Image.new('P', (w, h))
        im.putpalette([v for c in RED + WHITE for v in colour(c)] + [0] * (768 - 96))
        im.putdata([v for row in p for v in row])
        im.save(os.path.join(folder, '%02x.png' % n))
        for k, pal in enumerate((RED, WHITE)):
            big = Image.new('RGB', (w, h), (216, 180, 72))
            big.putdata([(216, 180, 72) if v == CLEAR else colour(pal[v]) for row in p for v in row])
            big = big.resize((w * 4, h * 4), 0)
            sheet.paste(big.crop((0, 0, min(165, w * 4), h * 4)), (i % 6 * 330 + k * 165, i // 6 * 204 + (48 - h) * 4))
    sheet.save(os.path.join(ROOT, 'build', 'art', 'fighters.png'))


if __name__ == '__main__':
    main()
