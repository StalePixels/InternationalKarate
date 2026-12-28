#!/usr/bin/env python3
"""The time of a pass of the original, from exact runs of its code.

usage: time.py     after rules.py. IK_ROM as there. Needs numpy.

Fits the time between two pictures to the frames that are in the second. pass_time in
src/game/fighters.c has these numbers, in units of 64 T-states.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import rules
from rules import OUT, SCENARIOS, orig

NAMES = ['demo', 'one1', 'two2', 'stick1']
PASSES = 500


def frame(n):
    at = 0xAB01 + orig.MEM[0x6547 + 2 * n] + 256 * orig.MEM[0x6548 + 2 * n]
    w, h = (orig.MEM[at] >> 5) + 4, (orig.MEM[at] & 31) + 17
    return w * h, h, sum(b != 0 for b in orig.MEM[at + 1:at + 1 + w * h])


def run(name):
    part, _, keys, pokes, flags = SCENARIOS[name]
    r = subprocess.run([os.path.join(OUT, 'original'), os.environ['IK_ROM'], os.path.join(OUT, 'part%d.bin' % part),
                        ';'.join('%d %d %d %d' % k for k in keys), ';'.join('%d %d %d' % p for p in pokes), str(PASSES), flags],
                       stdout=subprocess.PIPE, universal_newlines=True, errors='replace', timeout=50)
    return r.stdout.split('\n')


def main():
    orig.use(1)
    with ThreadPoolExecutor(4) as pool:
        logs = list(pool.map(run, NAMES))
    rows, times = [], []
    for log in logs:
        before = None
        for s in log:
            m = re.match(r'D \d+ x=(..)..(..).. look=(..)(..) .*frame=(..)(..) .*time=(\d+)', s)
            if m:
                x0, x1, l0, l1, f0, f1 = (int(v, 16) for v in m.groups()[:6])
                t = int(m.group(7))
                if before is not None:
                    row = [1]
                    for x, look, f in ((x0, l0, f0), (x1, l1, f1)):
                        size, h, ink = frame(f)
                        row += [size if look else 0, h if look else 0, 0 if look else 1, ink, (6 - (x >> 3)) if not look and x < 48 else 0]
                    rows.append(row)
                    times.append(t - before)
                before = t
            else:
                before = None
    a, b = np.array(rows, float), np.array(times, float)
    keep = b < 700000
    a, b = a[keep], b[keep]
    k = np.linalg.lstsq(a, b, rcond=None)[0]
    left = b - a @ k
    names = ['always'] + ['%s %d' % (n, p) for p in (0, 1) for n in ('bytes, right', 'rows, right', 'left', 'ink', 'columns out')]
    for n, v in zip(names, k):
        print('%-16s %9.1f T  %8.2f units' % (n, v, v / 64))
    print('%d passes, mean %.0f T, error %.0f T, most %.0f T' % (len(b), b.mean(), left.std(), abs(left).max()))


if __name__ == '__main__':
    if 'IK_ROM' not in os.environ:
        sys.exit('IK_ROM is missing')
    main()
