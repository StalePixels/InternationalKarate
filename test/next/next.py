#!/usr/bin/env python3
"""The game on the Next beside the rules on this computer.

usage: next.py [-60] [NAME ...]

Runs the NEX in the pinesy harness with scenarios of test/rules/rules.py. The rules on this
computer get the same keys and changes of memory, and the Next's ROM for their random
numbers. They must have the same state at each picture. Then it shows the time of a pass
beside the time that the original needs for the same frames.

IK_HARNESS is the folder of pinesy-harness. IK_BUILD is release, or debug. Run rules.py first.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'test', 'rules'))
import rules  # noqa: E402
from rules import OUT, SCENARIOS, orig  # noqa: E402

NAMES = ['demo', 'one0', 'two1', 'two2', 'stick1', 'tour0', 'tour1', 'tour2', 'time1', 'leave']
SECONDS, PICTURES = 110, 600


def frame_time(n, look, x, sizes={}):
    if not sizes:
        orig.use(1)
        for f in range(0x2F):
            at = 0xAB01 + orig.MEM[0x6547 + 2 * f] + 256 * orig.MEM[0x6548 + 2 * f]
            w, h = (orig.MEM[at] >> 5) + 4, (orig.MEM[at] & 31) + 17
            sizes[f] = h, sum(b != 0 for b in orig.MEM[at + 1:at + 1 + w * h])
    h, ink = sizes[n]
    return ink * 350 + (h * 168 if look else 60500 + max(0, 6 - (x >> 3)) * 15870)


def run(name, sixty):
    part, _, keys, pokes, flags = SCENARIOS[name]
    log = os.path.join(OUT, 'next-%s%s.log' % (name, '-60' if sixty else ''))
    # only these places have a name on the Next
    known = {0x684D, 0x684E, 0x7366, 0x736C, 0x6FAB, 0x6FAC, 0x6FB1, 0x6FB2, 0x6F20, 0x6F21}
    pokes = [p for p in pokes if p[1] in known]
    keys, pokes = ';'.join('%d %d %d %d' % k for k in keys), ';'.join('%d %d %d' % p for p in pokes)
    env = dict(os.environ, IK_LOG=log, IK_PART=str(part), IK_PICTURES=str(PICTURES), IK_KEYS=keys, IK_POKES=pokes, IK_60='1' if sixty else '')
    where = subprocess.run([os.path.join(HERE, 'look.sh'), 'next-' + name + ('-60' if sixty else ''), str(SECONDS), os.path.join(HERE, 'next.lua')], env=env,
                           stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    if not os.path.exists(log + '.rom'):
        return '%s: the game did not start. %s' % (name, where)
    lines = [s for s in open(log).read().split('\n') if s.startswith('D ') and 'time=' in s]
    # after a break in the log, the last line can be half there
    host = subprocess.run([os.path.join(OUT, 'host'), log + '.rom', os.path.join(OUT, 'part%d.bin' % part), keys, pokes, str(PICTURES), ''],
                          stdout=subprocess.PIPE, universal_newlines=True).stdout.split('\n')
    # the table of the best scores, each time that the options wait
    tables = [s for s in open(log, errors='replace').read().split('\n') if s.startswith('T ')]
    theirs = [a for a, b in zip(host, host[1:]) if a.startswith('T ') and b == 'K']
    if tables != theirs[:len(tables)]:
        return '%s: DIFFERENT best scores\n   next   %s\n   rules  %s' % (name, tables, theirs)
    host = [s for s in host if s.startswith('D ')]
    times, model, before = 0, 0, None
    for i, s in enumerate(lines):
        a, t = s.rsplit(' time=', 1)
        if i >= len(host) or a != host[i]:
            return '%s: DIFFERENT at picture %d\n   before %s\n   next   %s\n   rules  %s' % (name, i + 1, lines[i - 1] if i else '', a, host[i] if i < len(host) else 'the end')
        m = re.match(r'D \d+ x=(..)..(..).. look=(..)(..) .*frame=(..)(..) ', a)
        x0, x1, l0, l1, f0, f1 = (int(v, 16) for v in m.groups())
        t = int(t)
        if before is not None and t - before < 720000:
            times += t - before
            model += 363660 + frame_time(f0, l0, x0) + frame_time(f1, l1, x1)
        before = t
    return '%s: equal, %d pictures. A pass takes %.1f%% of the original\'s time' % (name, len(lines), 100 * times / max(1, model))


def main():
    args = [a for a in sys.argv[1:] if a != '-60']
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda n: run(n, '-60' in sys.argv), args or NAMES))
    print('\n'.join(results))
    sys.exit(any(': equal' not in r for r in results))


if __name__ == '__main__':
    main()
