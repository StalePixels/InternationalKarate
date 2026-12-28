#!/usr/bin/env python3
"""The time between two pictures on the Next beside the original's, where more happens than a pass.

usage: waits.py [NAME ...]      after next.py with the same names

Runs the original's code with the same keys, memory and ROM as the log of next.py, with
exact times. Then it shows each kind of longer wait: what happened, how often, and both times.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rules'))
sys.path.insert(0, HERE)
from rules import OUT, SCENARIOS  # noqa: E402


def intervals(text):
    """For each picture: the time since the one before, and what the letters between say."""
    out, last, between = {}, None, ''
    for s in text.split('\n'):
        m = re.match(r'(\w) ?(\S*).*time=(\d+)', s)
        if not m:
            continue
        kind, arg, t = m.groups()
        if kind == 'D':
            if last is not None:
                out[int(arg)] = int(t) - last, between
            last, between = int(t), ''
        elif kind != 'N' or not between.endswith('N'):
            between += kind + (arg if kind in 'J' else '')
    return out


def run(name):
    part, _, keys, pokes, flags = SCENARIOS[name]
    log = os.path.join(OUT, 'next-%s.log' % name)
    known = {0x684D, 0x684E, 0x7366, 0x736C, 0x6FAB, 0x6FAC, 0x6FB1, 0x6FB2, 0x6F20, 0x6F21}
    ours = intervals(open(log).read())
    r = subprocess.run([os.path.join(OUT, 'original'), log + '.rom', os.path.join(OUT, 'part%d.bin' % part), ';'.join('%d %d %d %d' % k for k in keys),
                        ';'.join('%d %d %d' % p for p in pokes if p[1] in known), str(min(400, max(ours))), flags], stdout=subprocess.PIPE, universal_newlines=True,
                       errors='replace', timeout=55)
    theirs = intervals(r.stdout)
    return [(theirs[n][1], theirs[n][0], ours[n][0], n) for n in theirs if n in ours and theirs[n][0] > 720000 and 'K' not in theirs[n][1]]


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        rows = [r for x in pool.map(run, sys.argv[1:]) for r in x]
    kinds = {}
    for what, a, b, n in rows:
        kinds.setdefault(what, []).append((a, b))
    for what, v in sorted(kinds.items()):
        a, b = sum(x for x, _ in v) / len(v), sum(y for _, y in v) / len(v)
        print('%-12s %3d times  original %6.0f ms  Next %6.0f ms  %+5.0f ms' % (what, len(v), a / 3500, b / 3500, (b - a) / 3500))
