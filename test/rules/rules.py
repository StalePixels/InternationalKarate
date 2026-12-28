#!/usr/bin/env python3
"""The rules of src/rules beside the original, at every picture.

usage: rules.py [NAME ...]

Compiles both for this computer. Each scenario has keys and changes of memory. The rules
must have the same state as the original's code at each picture, and the judge, the title
and the other events in the same order. IK_ROM is the 16K ROM of the 48K Spectrum.
"""
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'build', 'test')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
import orig  # noqa: E402

START = 1000000                 # the title has waited once
ONE, TWO, DEMO = 0, 1, None
P1 = [(2, 1), (2, 2), (1, 2), (0, 3), (0, 2), (0, 1), (1, 0), (2, 0), (1, 1)]     # up and round, then the button
P2 = [(5, 1), (5, 0), (6, 1), (7, 1), (7, 2), (7, 3), (6, 3), (5, 2), (6, 2)]
STICK = [8, 9, 1, 5, 4, 6, 2, 10, 16]


def begin(mode):
    """G is down all the time: it ends the tune, starts each game, and is the name for a
    good score. Only the options see the mode."""
    keys = [(0, 99 * START, 1, 4)]
    if mode is not None:
        keys.append((0, 99 * START, 3, mode))
    return keys


def play(seed, sets, end, start=8):
    """Random moves, held for some passes. They go on after a new start of the game."""
    r, keys = random.Random(seed), []
    for s in sets:
        at = start
        while at < end:
            n = r.choice((1, 2, 3, 5, 8, 13))
            if r.random() < .85:
                bits = [r.randrange(8)] + ([8] if r.random() < .55 else [])
                if s is STICK:
                    keys.append((at, at + n, 8, sum(s[b] for b in bits)))
                else:
                    keys += [(at, at + n) + s[b] for b in bits]
            at += n + r.choice((0, 0, 1, 3))
    return [(a + n * START, b + n * START, row, bit) for n in range(1, 6) for a, b, row, bit in keys]


def wins(p, passes):
    """Fighter p gets to one hit from a bout."""
    return [(n, 0x684D + p, 14) for n in passes]


SCENARIOS = {
    'demo': (1, 5000, begin(DEMO), [], ''),
    'demo2': (2, 5000, begin(DEMO), [(5, 0x6754, 77)], ''),
    'nokempston': (1, 2500, begin(TWO) + play(3, [P1, P2], 2400), [], 'n'),
    'leave': (1, 600, begin(ONE) + [(n * START + 50 + 70 * n, n * START + 51 + 70 * n, 4, 3) for n in range(1, 9)], [], ''),
}
for i in range(6):
    SCENARIOS['one%d' % i] = (1 + i % 2, 4000, begin(ONE) + play(10 + i, [P1], 3900), [], '')
    SCENARIOS['two%d' % i] = (1 + i % 2, 4000, begin(TWO) + play(20 + i, [P1, P2], 3900), [], '')
    SCENARIOS['stick%d' % i] = (1 + i % 2, 3000, begin(i % 2) + play(30 + i, [P1, STICK] if i % 2 else [STICK], 2900), [], '')
    # a win of the bout again and again, through the extra scenes and all rooms
    SCENARIOS['tour%d' % i] = (1 + i % 2, 3000, begin(i // 2 % 2) + play(40 + i, [P1, P2] if i // 2 % 2 else [P1], 2900),
                               wins(i // 2 % 2 and i // 4, range(25, 3000, 60)), '')
    # the clock is nearly at its end, with points
    SCENARIOS['time%d' % i] = (1 + i % 2, 1500, begin(TWO), [(n, a, v) for n in range(20, 1500, 40) for a, v in
                               ((0x6FAC + 6 * (i % 2), 0x30), (0x6FAB + 6 * (i % 2), 0x31), (0x684D, i % 3), (0x684E, i // 2))], '')


def lines(program, name):
    part, passes, keys, pokes, flags = SCENARIOS[name]
    r = subprocess.run([os.path.join(OUT, program), os.environ['IK_ROM'], os.path.join(OUT, 'part%d.bin' % part),
                        ';'.join('%d %d %d %d' % k for k in keys), ';'.join('%d %d %d' % p for p in pokes), str(passes), flags + 'f'],
                       stdout=subprocess.PIPE, universal_newlines=True, errors='replace', timeout=40)
    out = [re.sub(' ?time=.*', '', s) for s in r.stdout.split('\n')]
    return [s for s in out if s and s[0] not in 'NIB']


def compare(name):
    a, b = lines('original', name), lines('host', name)
    last = a[-1] if a else ''
    if len(a) > 2 and a[-1].startswith('END'):
        return name + ': the original stopped: ' + last
    # the rules show the title once more for each letter
    b = [s for i, s in enumerate(b) if not (s[0] == 'T' and i + 1 < len(b) and b[i + 1][0] == 'T')]
    a = [s for i, s in enumerate(a) if not (s[0] == 'T' and i + 1 < len(a) and a[i + 1][0] == 'T')]
    a, b = [[re.sub(r'(?<=^T ).*', '', s) if 'letters' in name else s for s in x] for x in (a, b)]
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return '%s: DIFFERENT at line %d\n   before   %s\n   original %s\n   ours     %s' % (name, i, a[i - 1] if i else '', x, y)
    if len(a) != len(b):
        return '%s: DIFFERENT length, %d and %d. %s' % (name, len(a), len(b), (a + b)[-1])
    events = {}
    for s in a:
        events[s[0]] = events.get(s[0], 0) + 1
    return '%s: equal, %s' % (name, ' '.join('%s %d' % e for e in sorted(events.items())))


if __name__ == '__main__':
    if 'IK_ROM' not in os.environ:
        sys.exit('IK_ROM is missing: the 16K ROM of the 48K Spectrum')
    os.makedirs(OUT, exist_ok=True)
    for part in (1, 2):
        orig.use(part)
        with open(os.path.join(OUT, 'part%d.bin' % part), 'wb') as f:
            f.write(orig.MEM[orig.FIRST:orig.FIRST + 40000])
    rules = [os.path.join(ROOT, 'src', 'rules', n) for n in ('state.c', 'fight.c', 'input.c', 'extra.c', 'game.c')]
    subprocess.run(['cc', '-O2', '-w', '-o', os.path.join(OUT, 'original'), os.path.join(HERE, 'original.c')], check=True)
    subprocess.run(['cc', '-O1', '-Wall', '-Wno-unused-parameter', '-DHOST', '-I', os.path.join(ROOT, 'src'), '-o', os.path.join(OUT, 'host'),
                    os.path.join(HERE, 'host.c')] + rules, check=True)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(compare, sys.argv[1:] or SCENARIOS))
    print('\n'.join(results))
    sys.exit(any('equal' not in r for r in results))
