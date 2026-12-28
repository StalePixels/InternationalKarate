#!/usr/bin/env python3
"""Makes data/game.bin from the PNGs in art/ and data/, and from the player's file.

usage: pack_game.py

The original's rooms are packed, and the fighters become tiles, so gfx/pictures.json cannot
describe them. A mask here is the finished picture XOR the original's pixels in a plain
form: 0xFF for ink and 0 for paper, or 0xF in 4 bits. src/view/load.c makes the same plain
form on the Next.

The file has these parts, one after the other. src/game/game.h has the sizes.
  rooms    5 masks of 256x192, one byte for each pixel: part 1, then part 2
  title    a picture of our own, 256x192
  sky      the same
  tiles    TILE_COUNT masks of 16x16, 4 bits for each pixel
  cells    CELL_COUNT masks of 8x8, one byte for each pixel
  data     the colours, 2 bytes each: 5 rooms, title and sky from index 32 to 226, the
           common ones, both fighters, the third group of the sprites, and the shadow in
           each room. Then the frames: FRAME_COUNT records of FRAME_SIZE bytes
"""
import os
import struct
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
import orig  # noqa: E402
import fighters  # noqa: E402
import small  # noqa: E402
from common import COMMON  # noqa: E402
from rooms import JUDGE, JUDGE_CELLS, NAMES, PLACE  # noqa: E402
from shapes import FRAME_COUNT, FRAMES, frame, room  # noqa: E402

ROOM_COLOURS = 195
TILES_MOST = 15
FRAME_SIZE = 38


def next_colour(c):
    """2 bytes for 3 bits each of red, green and blue."""
    r, g, b = c
    return bytes([r << 5 | g << 2 | b >> 1, b & 1])


def from_rgb(palette, i):
    return tuple(int(v * 7 / 255 + .5) for v in palette[3 * i:3 * i + 3])


def picture(path):
    im = Image.open(os.path.join(ROOT, path))
    if im.size != (256, 192) or im.mode != 'P':
        raise SystemExit(path + ' is not a palette PNG of 256x192')
    pal = im.getpalette()
    return bytes(im.getdata()), b''.join(next_colour(from_rgb(pal, i)) for i in range(32, 32 + ROOM_COLOURS))


def room_plain(name):
    """The ink of a room with its judge: 32 bytes for each line, 192 lines."""
    pixels, _ = room(*PLACE[name])
    out = bytearray(6144)
    for y in range(128):
        at = (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2
        out[32 * y:32 * y + 32] = pixels[at:at + 32]
    for i, (row, column) in enumerate(JUDGE_CELLS):
        for y in range(8):
            out[32 * (8 * row + y) + column] = orig.MEM[JUDGE + 8 * i + y]
    return out


def cover(used, w, h):
    """Few tiles of 16x16 that have every used pixel: rows of tiles, each from its own first pixel."""
    best = None
    for top in range(-15, 1):
        tiles = []
        for y in range(top, h, 16):
            xs = sorted({x for x, v in used if y <= v < y + 16})
            while xs:
                tiles.append((xs[0], y))
                xs = [x for x in xs if x >= tiles[-1][0] + 16]
        if best is None or len(tiles) < len(best):
            best = tiles
    return best


def main():
    out = bytearray()
    colours = bytearray()
    for name in NAMES:
        art, pal = picture('art/rooms/%s.png' % name)
        plain = room_plain(name)
        out += bytes(v ^ (0xFF if plain[i >> 3] >> (7 - (i & 7)) & 1 else 0) for i, v in enumerate(art))
        colours += pal
    for name in ('title', 'sky'):
        art, pal = picture('data/%s.png' % name)
        out += art
        colours += pal
    orig.use(1)
    tiles, records = bytearray(), bytearray()
    for n in range(FRAME_COUNT):
        if n not in FRAMES:
            records += records[:FRAME_SIZE]     # the original shows frame 0 for it: 0x24 is in a script
            continue
        im = Image.open(os.path.join(ROOT, 'art', 'fighters', '%02x.png' % n))
        w, h = im.size
        art, bits = im.load(), frame(n)
        used = {(x, y) for y in range(h) for x in range(w) if art[x, y] != fighters.CLEAR}
        places = cover(used, w, h)
        if len(places) > TILES_MOST:
            raise SystemExit('frame %02x has %d tiles' % (n, len(places)))
        ink = sum(any(bits[y][x:x + 8]) for y in range(h) for x in range(0, w, 8))
        records += struct.pack('<HBBBH', len(tiles) // 128, len(places), w // 8, h, ink)
        records += b''.join(struct.pack('bb', *p) for p in places).ljust(2 * TILES_MOST + 1, b'\0')
        for tx, ty in places:
            for y in range(ty, ty + 16):
                for x in range(tx, tx + 16, 2):
                    v = 0
                    for k in (x, x + 1):
                        inside = 0 <= k < w and 0 <= y < h
                        v = v << 4 | ((art[k, y] if inside else fighters.CLEAR) ^ (15 if inside and bits[y][k] else 0))
                    tiles.append(v)
    out += tiles
    cells = Image.open(os.path.join(ROOT, 'art', 'small', 'cells.png'))
    data, at = bytes(cells.getdata()), 0
    for address, wide, high, _ in small.CELLS:
        for i in range(wide * high * 8):
            v = orig.MEM[address + i]
            out += bytes(data[at + k] ^ (0xFF if v >> (7 - k) & 1 else 0) for k in range(8))
            at += 8
    colours += b''.join(next_colour(c) for c in COMMON + fighters.RED + fighters.WHITE + small.SPRITE)
    for name in NAMES:                          # the shadow: the floor under the fighters, darker
        art = Image.open(os.path.join(ROOT, 'art', 'rooms', name + '.png'))
        pal, px = art.getpalette(), art.load()
        c = [from_rgb(pal, px[x, y]) for x in range(0, 200, 3) for y in range(178, 186)]
        colours += next_colour(tuple(int(sum(v[i] for v in c) / len(c) * .5 + .3) for i in range(3)))
    out += colours + records
    with open(os.path.join(ROOT, 'data', 'game.bin'), 'wb') as f:
        f.write(out)
    print('TILE_COUNT %d, CELL_COUNT %d, colours %d, records %d, all %d' % (len(tiles) // 128, small.COUNT, len(colours), len(records), len(out)))
    print('the most tiles in a frame: %d' % max(records[FRAME_SIZE * n + 2] for n in range(FRAME_COUNT)))


if __name__ == '__main__':
    main()
