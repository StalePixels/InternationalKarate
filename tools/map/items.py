#!/usr/bin/env python3
"""Writes tools/map/map.json: where each thing is in the disk image.

usage: items.py

The tables below have the addresses of part 1. LATE says that part 2 has the thing 6 bytes
later. The code is what dis.py reaches from the start of the game.
"""
import json
import os

import orig
from dis import trace

HERE = os.path.dirname(os.path.abspath(__file__))
LATE, SAME = 6, 0
START = 0x6BC0
VOICES = {'begin': (0xC9F4, 0xCA6B, 0x180), 'half': (0xC9FC, 0xCBEB, 0x140), 'point': (0xCA04, 0xCD2B, 0x130), 'red': (0xCA0C, 0xCE5B, 0x150),
          'white': (0xCA14, 0xCFAB, 0x160), 'full': (0xCA1C, 0xD10B, 0x160), 'stop': (0xCA24, 0xD26B, 0x180)}
# name, kind, address, length, shift, what for
TABLES = [
    ('state/fighters', 'state', 0x61C6, 27, SAME, 'places, looks, moves, steps, frames'),
    ('rules/scripts', 'table', 0x6419, 302, SAME, 'the moves: 16 bytes each, frames, 0xFF ends'),
    ('fighters/table', 'table', 0x6547, 94, SAME, 'an offset from 0xAB01 for each frame'),
    ('rules/over-right', 'table', 0x6610, 16, SAME, 'the way of a somersault: x, y'),
    ('rules/over-left', 'table', 0x6620, 16, SAME, 'the same to the left'),
    ('rules/jump', 'table', 0x6632, 16, SAME, 'the way of a jump'),
    ('code/walk-back', 'code', 0x66D6, 12, SAME, 'the jump at 0x66D4 leads here when it is changed'),
    ('state/random', 'state', 0x6754, 2, SAME, 'the place in the ROM of the last random number'),
    ('rules/computer', 'table', 0x6788, 48, SAME, 'six rows of 8 moves'),
    ('rules/calm', 'table', 0x67B8, 10, SAME, 'moves of the other one, and moves when it is calm'),
    ('state/computer', 'state', 0x6847, 8, SAME, 'what the computer looks at, the mode, the points'),
    ('state/scores', 'state', 0x68A0, 12, SAME, 'two scores of 5 digits, and what waits for each'),
    ('rules/attacks', 'table', 0x6AE0, 10, SAME, 'the 9 frames that hit'),
    ('rules/hits', 'table', 0x6AEA, 160, SAME, '16 rows of 10: frames, distances, the fall'),
    ('state/attack', 'state', 0x6B8A, 8, SAME, 'the hit that is looked at'),
    ('state/first', 'table', 0x6BCF, 27, SAME, 'the start of the state at 0x61C6'),
    ('state/keys', 'state', 0x6E13, 4, SAME, 'directions and held keys of both players'),
    ('small/lamp', 'cells', 0x6EDE, 1, SAME, 'a lamp of the panel'),
    ('texts/names', 'text', 0x6EE6, 14, SAME, 'the panel'),
    ('panel/lamps', 'table', 0x6EF4, 12, SAME, 'the places of the lamps'),
    ('texts/bonus', 'text', 0x6F00, 32, SAME, 'the time as points'),
    ('state/room', 'state', 0x6F20, 2, SAME, 'the room and the laps'),
    ('state/clock', 'state', 0x6FAA, 3, LATE, 'the clock'),
    ('state/rounds', 'state', 0x6FE3, 2, LATE, 'rounds and blocks'),
    ('voices/table', 'table', 0x704D, 18, LATE, 'a routine for each word'),
    ('texts/words', 'text', 0x705F, 45, LATE, 'what the judge says, 5 each'),
    ('texts/prices', 'text', 0x708C, 56, LATE, '7 each. The byte before the last ones of the words is 0x7083, the word of the moment'),
    ('small/bubble', 'cells', 0x70C4, 5, LATE, 'the bubble'),
    ('small/bubble-map', 'table', 0x70EC, 15, LATE, 'its 5 x 3 cells'),
    ('texts/won', 'text', 0x718E, 64, LATE, '32 each'),
    ('state/extra', 'state', 0x7248, 4, LATE, 'the extra scene'),
    ('state/flying', 'state', 0x7268, 2, LATE, 'the thing that flies now'),
    ('small/flying', 'cells', 0x726A, 8, LATE, 'the things that fly: 4 of 2 cells'),
    ('state/flying-now', 'state', 0x72AA, 2, LATE, 'the counter and the number of the thing'),
    ('rules/flying', 'table', 0x72AC, 28, LATE, '7 things: a place on the screen, the way, the shape'),
    ('state/extra-next', 'state', 0x7366, 1, LATE, 'which extra scene is next'),
    ('texts/last', 'text', 0x74A3, 12, LATE, 'the first 6 for the last bout'),
    ('state/price', 'state', 0x74E5, 3, LATE, 'the frame that hit, and whose score'),
    ('rules/prices', 'table', 0x74E8, 30, LATE, 'the frames, the price of a half point, and of a full one'),
    ('rules/stick', 'table', 0x757E, 31, LATE, 'the joysticks'),
    ('rules/turned', 'table', 0x75E7, 20, LATE, 'moves for a fighter who looks left'),
    ('rules/fly', 'table', 0x775F, 20, LATE, 'the way of the flying kick'),
    ('texts/boards', 'text', 0x7889, 15, LATE, '5 each'),
    ('rules/mirror', 'table', 0x9000, 256, SAME, 'bits the other way round'),
    ('small/judge', 'cells', 0xA301, 19, SAME, 'the judge: 1, 3 and 3 times 5 cells'),
    ('tune/state', 'state', 0xA719, 12, SAME, 'where both voices are, and the length of a note'),
    ('tune/notes', 'table', 0xA7D5, 54, SAME, 'half a wave for each note'),
    ('tune/tom', 'table', 0xA8B8, 24, SAME, 'how many waves the tom has'),
    ('tune/first', 'stream', 0xA8D0, 226, SAME, 'the first voice'),
    ('tune/second', 'stream', 0xA9B2, 226, SAME, 'the second voice'),
    ('small/plane', 'cells', 0xD4AE, 18, SAME, 'the plane: 6 x 3 cells'),
    ('small/wheels', 'cells', 0xD53E, 1, SAME, 'what hangs under it'),
    ('texts/flight', 'text', 0xD546, 45, SAME, 'the banner, column by column from the right'),
    ('texts/best', 'text', 0xD581, 15, SAME, 'the head of the table'),
    ('texts/table', 'text', 0xD590, 70, SAME, '5 rows of 14: a colour, then characters'),
    ('texts/notice', 'text', 0xD5D6, 128, SAME, 'under the table'),
    ('state/entry', 'state', 0xD708, 2, SAME, 'the score that can have a name'),
    ('texts/menu', 'text', 0xD765, 60, SAME, '6 lines of 10'),
    ('state/keyboard', 'table', 0xD7DF, 9, SAME, 'the start of the ROM\'s keyboard state'),
    ('small/boards', 'cells', 0xD816, 3, SAME, 'the boards and the top of the table'),
    ('small/legs', 'table', 0xD82E, 16, SAME, 'two legs, 4 lines for each byte'),
    ('small/broken', 'cells', 0xD83E, 2, SAME, 'broken boards'),
    ('texts/places', 'text', 0xD953, 18, SAME, 'the rooms, 6 each'),
    ('state/column', 'state', 0xD3EB, 1, SAME, 'the column of the banner that comes next'),
]
UNUSED = [
    ('unused/adam', 0xA7A1, 4, 'a name'), ('unused/loader', 0x9300, 4096, 'what the loader of a tape left. The room goes here'),
    ('unused/room', 0x8000, 4096, 'a picture of a room. The screen is built here'), ('unused/colours', 0x9100, 512, 'its colours'),
    ('unused/behind', 0xA400, 512, 'colours. Those of the room go here'),
]


def pieces(places):
    out = []
    for p in places:
        if out and sum(out[-1]) == p:
            out[-1][1] += 1
        else:
            out.append([p, 1])
    return [{'file': 1, 'offset': a, 'length': n} for a, n in out]


def main():
    disk = orig.Disk()
    items = [{'id': 'disk/headers', 'kind': 'header', 'pieces': [{'file': 1, 'offset': a, 'length': n} for a, n in disk.headers], 'used_by': 'the emulator'}]
    items.append({'id': 'disk/directory', 'kind': 'header', 'pieces': pieces([p + i for p in disk.sectors[:4] for i in range(512)]), 'used_by': '+3DOS'})
    for name in disk.files:
        places = disk.places(name)
        if not places:
            continue                            # a text for the catalogue
        size = disk.data[places[16]] | disk.data[places[17]] << 8
        items.append({'id': 'disk/head-' + name.lower(), 'kind': 'header', 'pieces': pieces(places[:128]), 'used_by': '+3DOS'})
        if name == 'IKS':
            items.append({'id': 'loading/screen', 'kind': 'screen', 'address': '0x4000', 'pieces': pieces(places[128:7040]), 'used_by': 'the loader'})
        elif size < 1000:
            items.append({'id': 'basic/' + name.lower(), 'kind': 'basic', 'pieces': pieces(places[128:128 + size]), 'used_by': 'BASIC'})
    for part in (1, 2):
        orig.use(part)
        mem, src, done = orig.MEM, orig.SRC, set()
        shift = LATE if part == 2 else 0

        def add(name, kind, at, n, used, **more):
            items.append(dict({'id': 'part%d-%s' % (part, name), 'kind': kind, 'address': '0x%04X' % at, 'pieces': pieces(src[at:at + n]), 'used_by': used}, **more))
            done.update(range(at, at + n))

        for name, kind, at, n, late, used in TABLES:
            at += shift if late else 0
            if name == 'texts/places':
                n = 18
            size = n * 8 if kind == 'cells' else n
            if kind == 'cells':
                add(name, kind, at, size, used, count=n)
            else:
                add(name, kind, at, size, used)
        for name, (_, at, n) in VOICES.items():
            add('voices/' + name, 'voice', at, n, 'the judge')
        for n in range(0x2F):
            offset = mem[0x6547 + 2 * n] | mem[0x6548 + 2 * n] << 8
            if offset or not n:
                at = 0xAB01 + offset
                w, h = (mem[at] >> 5) + 4, (mem[at] & 31) + 17
                add('fighters/%02x' % n, 'bitmap', at, 1 + w * h, 'the frame table', width_bytes=w, height=h, skip=1, ink='black')
        pointers = 0x6F22 + (0 if part == 1 else 0)
        count = 2 if part == 1 else 3
        add('rooms/table', 'table', pointers, 2 * count, 'the routine that draws a room')
        for n in range(count):
            at = start = mem[pointers + 2 * n] | mem[pointers + 2 * n + 1] << 8
            for _ in range(2):
                while mem[at]:
                    at += 1 + (mem[at] & 0x7F) if mem[at] & 0x80 else 2
                at += 1
            add('rooms/%d' % n, 'packed', start, at - start, 'the room table')
        code, _, _ = trace([START] + [v[0] for v in VOICES.values()])
        where = sorted({a + i for a, (n, _) in code.items() for i in range(n)} - done)
        run = []
        for a in where + [None]:
            if run and a != run[-1] + 1:
                add('code/%04x' % run[0], 'code', run[0], len(run), 'the game')
                run = []
            if a is not None:
                run.append(a)
        for name, at, n, used in UNUSED:
            add(name, 'unused', at, n, used)
    with open(os.path.join(HERE, 'map.json'), 'w') as f:
        f.write('[\n' + ',\n'.join(json.dumps(i) for i in items) + '\n]\n')
    print(len(items), 'items')


if __name__ == '__main__':
    main()
