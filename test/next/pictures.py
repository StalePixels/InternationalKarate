#!/usr/bin/env python3
"""The pictures on the Next beside the art, pixel for pixel.

usage: pictures.py [NAME ...]

Runs scenarios as next.py does, and takes snapshots when all moves of a pass are over. Each
must be the room of art/rooms with both fighters of art/fighters at the places of the log,
in the area between the panel and the last line of characters. The place of the judge's
words and of the price of a hit is left out. The variables are those of next.py.
"""
import glob
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'test', 'rules'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'art'))
from rules import OUT, SCENARIOS  # noqa: E402
import fighters  # noqa: E402

NAMES = ['two1', 'two2', 'tour0', 'tour1', 'demo']
ROOMS = {1: ['egypt', 'japan'], 2: ['sydney', 'rio', 'newyork']}
LEFT, TOP = 96, 48                      # the display in a snapshot of 720 x 288


def run(name):
    part, _, keys, pokes, _ = SCENARIOS[name]
    log = os.path.join(OUT, 'pictures-%s.log' % name)
    known = {0x684D, 0x684E, 0x7366, 0x736C, 0x6F20, 0x6F21}
    at = list(range(14, 460, 5))
    env = dict(os.environ, IK_LOG=log, IK_PART=str(part), IK_PICTURES='470', IK_KEYS=';'.join('%d %d %d %d' % k for k in keys),
               IK_POKES=';'.join('%d %d %d' % p for p in pokes if p[1] in known), IK_SHOTS=' '.join('%d+7' % p for p in at))
    where = subprocess.run([os.path.join(HERE, 'look.sh'), 'pictures-' + name, '100', os.path.join(HERE, 'next.lua')], env=env,
                           stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    lines = open(log).read().split('\n')
    state, shots = {}, []
    time, front = {}, 1
    for s in lines:
        if s.startswith('F '):
            front = int(s[2:])
        t = re.match(r'D (\d+) .*time=(\d+)', s)
        if t:
            time[int(t.group(1))] = int(t.group(2))
        m = re.match(r'D (\d+) x=(..)(..)(..)(..) look=(..)(..) .*move=(..)(..) .*frame=(..)(..) shown=(..) .*room=(..)', s)
        if m:
            last = [int(m.group(1))] + [int(v, 16) for v in m.groups()[1:]]
            last.append(front)
            state[last[0]] = last
            clean = True
        elif s.startswith('V'):
            clean = False
        elif s.startswith('SHOT'):
            shots.append((last, clean, int(s.split()[1].split('+')[0])))
    files = sorted(glob.glob(os.path.join(where, 'snap', 'tbblue', '*.png')))
    good, bad, skipped = 0, [], 0
    for (d, clean, want), path in zip(shots, files):
        if d[0] != want or not clean or time.get(want + 1, 0) - time[want] < 8 * 69888:      # the next one came too soon
            skipped += 1
            continue
        n, x0, y0, x1, y1, l0, l1, m0, m1, f0, f1, shown, room, front = d
        expect = Image.open(os.path.join(ROOT, 'art', 'rooms', ROOMS[part][room] + '.png')).convert('RGB')
        px = expect.load()
        both = [(0, x0, y0, l0, f0), (1, x1, y1, l1, f1)]
        for p, x, y, look, f in both if front else both[::-1]:
            if not shown & (1 << p):
                continue
            name_f = os.path.join(ROOT, 'art', 'fighters', '%02x.png' % f)
            art = Image.open(name_f if os.path.exists(name_f) else os.path.join(ROOT, 'art', 'fighters', '00.png'))
            pal = (fighters.RED, fighters.WHITE)[p]
            top = 175 - y + 48 - art.height
            for v in range(art.height):
                for u in range(art.width):
                    c = art.getpixel((u, v))
                    sx = (x & 0xF8) + (u if look else 47 - u)
                    if c != fighters.CLEAR and 0 <= sx < 256 and 0 <= top + v < 192:
                        px[sx, top + v] = (1, 2, 3) if c == fighters.SHADE else fighters.colour(pal[c])
        got = Image.open(path).convert('RGB').load()
        wrong = 0
        for y in range(26, 184):
            for x in range(256):
                if shown == 2 and x >= 160 and y >= 128:
                    continue                    # the boards
                a, b = px[x, y], got[LEFT + 2 * x, TOP + y]
                if a != (1, 2, 3) and any(abs(i - j) > 6 for i, j in zip(a, b)):
                    wrong += 1
        if wrong > (64 if shown == 2 else 0):       # what flies is not in the art of the room
            bad.append('%d: %d pixels' % (n, wrong))
        else:
            good += 1
    return name, good, bad, skipped


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, sys.argv[1:] or NAMES))
    for name, good, bad, skipped in results:
        print('%s: %d pictures equal, %d different, %d left out. %s' % (name, good, len(bad), skipped, ', '.join(bad[:8])))
    sys.exit(any(r[2] for r in results))
