#!/usr/bin/env python3
"""The sounds of the Next beside the original's.

usage: sounds.py

Both run the same scenario, with a bout that red wins. For the tune: the AY's tones must
have the pitch of the original's notes, and each note its length. For the voices and the
noise: how long the speaker changes, how often, and when the longest rests come. The
variables are those of test/next/next.py and IK_ROM.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'test', 'rules'))
from rules import OUT, orig  # noqa: E402

KEYS, POKES, PICTURES = '0 99000000 1 4;0 99000000 3 1', '20 26701 14', 110


def follow(at, n):
    """The next n notes from the start of a voice."""
    out, back = [], 0xA71E if at == 0xA8D0 else 0xA722
    while len(out) < n:
        at += 1
        if orig.MEM[at] == 0x40:
            at = orig.MEM[back] | orig.MEM[back + 1] << 8
        out.append(orig.MEM[at])
    return out


def bursts(events):
    """The speaker's changes in groups with less than 20 ms between them: length and count. A
    word of the original can leave the speaker on, and then the next one starts with a change
    of its own: that one does not count."""
    out, last, value = [], None, 0
    for t, v in events:
        if (v ^ value) & 16:
            if last is None or t - last > 70000 or (out[-1][2] == 1 and t - last > 30000):
                out.append([t, t, 0])
            out[-1][1] = t
            out[-1][2] += 1
            last = t
        value = v
    return [(b - a, n) for a, b, n in out if n > 20]


def speaker(text, notes):
    """The writes that are not part of a tune: the original plays that on the speaker as well."""
    out, tune = [], False
    for s in text.split('\n'):
        if s.startswith('N'):
            tune = True
        elif s[:1] in 'DJKFX' and s:
            tune = False
        m = re.match(r'O (?:(\d+) (\d+)$|(\d+) time=(\d+))', s)
        if m and not tune:
            out.append((int(m.group(1)), int(m.group(2))) if m.group(1) else (int(m.group(4)), int(m.group(3))))
    return out


def right_tones(writes, first, second, table):
    """How many of the notes with two voices have their tones in the log of the AY, in their order."""
    want = [(table[(a + 12) & 255], table[(b + 12) & 255]) for a, b in zip(first, second) if not (a + 12) & 0x80]
    want = [(a * 97 // 16, b * 97 // 16, a != 1, b != 1) for a, b in want]
    got = [(g[0] | g[1] << 8, g[2] | g[3] << 8, bool(g[8]), bool(g[9])) for t, r, g in writes if r == 9]
    at = hits = 0                               # a drum has writes of its own between the notes
    for w in want:
        while at < len(got) and got[at] != w:
            at += 1
        hits += at < len(got)
        at += 1
    return hits, len(want)


def ay_log(text):
    """The writes to the AY with all registers after each, in a list for each picture."""
    regs, groups = [0] * 16, [[]]
    for s in text.split('\n'):
        m = re.match(r'A (\d+) (\d+) time=(\d+)', s)
        if m:
            r, v, t = (int(x) for x in m.groups())
            regs[r] = v
            groups[-1].append((t, r, list(regs)))
        elif s.startswith('D') and groups[-1]:
            groups.append([])
    return groups


def next_run(name, seconds, keys):
    log = os.path.join(OUT, name + '.log')
    env = dict(os.environ, IK_LOG=log, IK_PART='1', IK_PICTURES=str(PICTURES), IK_KEYS=keys, IK_POKES=POKES, IK_SOUND='1')
    subprocess.run([os.path.join(ROOT, 'test', 'next', 'look.sh'), name, str(seconds), os.path.join(ROOT, 'test', 'next', 'next.lua')], env=env,
                   stdout=subprocess.DEVNULL)
    with open(log) as f:
        return f.read()


def main():
    orig.use(1)
    log = os.path.join(OUT, 'sound.log')
    with ThreadPoolExecutor(2) as pool:
        ours, title = pool.map(lambda a: next_run(*a), (('sound', 60, KEYS), ('sound-title', 60, '')))
    theirs = subprocess.run([os.path.join(OUT, 'original'), log + '.rom', os.path.join(OUT, 'part1.bin'), KEYS, POKES, str(PICTURES), 's'], stdout=subprocess.PIPE,
                            universal_newlines=True, errors='replace').stdout
    bad = 0
    table = [orig.MEM[0xA7D5 + i] for i in range(128)]
    # The title's tune, past its end. A voice has 224 notes.
    hits, all_notes = right_tones(ay_log(title)[0], follow(0xA8D0, 300), follow(0xA9B2, 300), table)
    print('the title: %d of %d notes with two voices have the right tones' % (hits, all_notes))
    bad += hits != all_notes
    # 27 notes after the bout, and for the flight. The first voice goes on from where the title left it.
    tunes = [g for g in ay_log(ours) if len(g) > 60]
    for k, after in enumerate(tunes):
        hits, all_notes = right_tones(after, follow(0xA8D0, 1 + 27 * (k + 1))[1 + 27 * k:], follow(0xA9B2, 27), table)
        print('tune %d: %d of %d notes with two voices have the right tones' % (k + 1, hits, all_notes))
        bad += hits != all_notes
    bad += len(tunes) != 2
    after = tunes[0]
    n = [int(s.split('=')[1]) for s in theirs.split('\n') if s.startswith('N')]
    n = n[1:28]                                 # the first is the title's
    length = (n[-1] - n[0]) / 3500 / 26
    span = (after[-1][0] - after[0][0]) / 3500 / 27
    print('a note: %.1f ms, the original %.1f ms' % (span, length))
    bad += abs(span - length) > 2
    a, b = bursts(speaker(theirs, 0)), bursts(speaker(ours, 0))
    for i, (x, y) in enumerate(zip(a, b)):
        ok = abs(x[0] - y[0]) < x[0] * .02 and abs(x[1] - y[1]) <= max(4, x[1] * .03)
        bad += not ok
        print('speaker %d: %d changes in %.0f ms, the original %d in %.0f ms%s' % (i + 1, y[1], y[0] / 3500, x[1], x[0] / 3500, '' if ok else '  DIFFERENT'))
    bad += len(a) != len(b)
    print('%d and %d sounds of the speaker' % (len(b), len(a)))
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
