#!/usr/bin/env python3
"""Paints the small pictures: art/small/cells.png, from the player's file.

They are cells of 8x8 pixels, one under the other, in the order of CELLS. The bubble and
the boards have common colours of Layer 2. The things that fly and the plane have the 16
colours of SPRITE. The lamp has 1 for its body and 2 for its light.

usage: small.py            and a sheet in build/art/small.png
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
import orig  # noqa: E402
import common as C  # noqa: E402

CLEAR = 227
# address, how many cells across and down, and what they are. The program has the same order.
CELLS = [
    (0x70C4, 5, 1, 'bubble'), (0x6EDE, 1, 1, 'lamp'), (0x726A, 2, 1, 'star'), (0x727A, 2, 1, 'star'), (0x728A, 2, 1, 'fire'), (0x729A, 2, 1, 'fire'),
    (0xD816, 1, 1, 'board'), (0xD81E, 1, 1, 'board'), (0xD826, 1, 1, 'cloth'), (0xD83E, 1, 1, 'broken'), (0xD846, 1, 1, 'broken'),
    (0xD4AE, 6, 3, 'plane'), (0xD53E, 1, 1, 'wheels'),
]
COUNT = sum(w * h for _, w, h, _ in CELLS)
LATE = 0x6F2A                   # part 2 has what is between here and the next address 6 bytes later
LATE_END = 0x7903

# The third group of 16 sprite colours. 3 is transparent.
SPRITE = [(0, 0, 0), (2, 2, 3), (4, 4, 5), (7, 0, 7), (6, 6, 7), (7, 7, 7), (7, 0, 0), (4, 0, 0), (7, 7, 2), (7, 5, 0), (5, 3, 0), (0, 1, 5),
          (3, 6, 7), (3, 3, 3), (7, 7, 5), (6, 5, 3)]
S_CLEAR = 3


def paint(address, w, h, kind):
    ink = {(x, y) for y in range(8 * h) for x in range(8 * w) if orig.MEM[address + 8 * (w * (y >> 3) + (x >> 3)) + (y & 7)] >> (7 - (x & 7)) & 1}
    if kind == 'bubble':                # five cells that have nothing to do with their neighbours
        out = [[C.BUBBLE if (x, y) in ink else CLEAR for x in range(40)] for y in range(8)]
        for x, y in ink:
            cell = x >> 3
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if a >> 3 == cell and a >= 0 and 0 <= b < 8 and (a, b) not in ink:
                    out[y][x] = C.BUBBLE_EDGE
            if cell == 1 and y == 0:
                out[y][x] = C.BUBBLE
        return out
    out = [[CLEAR] * (8 * w) for _ in range(8 * h)]
    outside = set()
    todo = [(x, y) for y in range(8 * h) for x in range(8 * w) if (x, y) not in ink and (x in (0, 8 * w - 1) or y in (0, 8 * h - 1))]
    while todo:
        x, y = p = todo.pop()
        if p in outside or p in ink or not (0 <= x < 8 * w and 0 <= y < 8 * h):
            continue
        outside.add(p)
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    for y in range(8 * h):
        for x in range(8 * w):
            dark, rim = (x, y) in ink, (x + 1, y) not in ink or (x, y + 1) not in ink
            top = (x - 1, y) not in ink or (x, y - 1) not in ink
            c = CLEAR
            if kind == 'lamp':
                c = (2 if x + y < 8 and not top else 1) if dark else CLEAR
            elif kind == 'star':
                middle = 5 <= x <= 10 and 2 <= y <= 5
                c = (5 if middle and top else 6 if top else 7) if dark else S_CLEAR
            elif kind == 'fire':
                far = abs(x - 7.5) + abs(y - 3.5) * 1.6
                c = (8 if far < 4 else 9 if far < 6.4 else 6) if dark else S_CLEAR
            elif kind == 'board':
                c = 9 if dark else 7 if y & 1 else 6
                if dark and rim:
                    c = C.LAMP_OFF2
            elif kind == 'cloth':
                c = C.RED if y < 6 else C.LAMP_OFF
                if y == 0:
                    c = C.PANEL_EDGE
            elif kind == 'broken':
                c = (C.LAMP_OFF2 if rim else 8) if dark else CLEAR
            elif kind == 'wheels':
                c = 1 if dark else S_CLEAR
            elif kind == 'plane':
                if x < 16 and dark:
                    c = 14                                      # the ropes of the banner
                elif dark:
                    c = 14 if top and y < 10 else 8 if y < 9 else 9 if y < 16 else 6
                    if rim and (x + 1, y) in outside or (x, y + 1) in outside:
                        c = 10 if y < 16 else 7
                    if 11 <= y <= 12:
                        c = 6                                   # a stripe along its side
                elif (x, y) not in outside:
                    c = 12
                else:
                    c = S_CLEAR
            out[y][x] = c
    return out


def main():
    orig.use(1)
    rows = []
    for item in CELLS:
        a = paint(*item)
        for r in range(item[2]):
            for k in range(item[1]):
                rows += [a[8 * r + y][8 * k:8 * k + 8] for y in range(8)]
    os.makedirs(os.path.join(ROOT, 'art', 'small'), exist_ok=True)
    im = Image.new('P', (8, 8 * COUNT))
    pal = [v for c in C.COMMON for v in C.rgb(c)]
    pal += [0] * (768 - len(pal))
    pal[681:684] = [255, 0, 255]
    im.putpalette(pal)
    im.putdata([v for r in rows for v in r])
    im.save(os.path.join(ROOT, 'art', 'small', 'cells.png'))
    sheet = Image.new('RGB', (900, 300), (216, 180, 72))
    x0 = 0
    for item in CELLS:
        a = paint(*item)
        sprite = item[3] in ('star', 'fire', 'plane', 'wheels')
        for y, r in enumerate(a):
            for x, v in enumerate(r):
                if v == CLEAR or sprite and v == S_CLEAR:
                    continue
                c = C.rgb((SPRITE if sprite else C.COMMON)[v])
                sheet.paste(c, (x0 + x * 6, y * 6 + 6, x0 + x * 6 + 6, y * 6 + 12))
        x0 += item[1] * 48 + 6
        if x0 > 850:
            break
    os.makedirs(os.path.join(ROOT, 'build', 'art'), exist_ok=True)
    sheet.save(os.path.join(ROOT, 'build', 'art', 'small.png'))


if __name__ == '__main__':
    main()
