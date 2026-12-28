#!/usr/bin/env python3
"""Decodes every item of map.json from the disk image, and names the bytes that are in none.

usage: check.py

Writes PNGs, sounds and texts to build/map/. It stops when an item is outside the file, when
two items of one part have the same byte, when a pointer leads to no item, or when a packed
room or a voice of the tune does not end where the item ends.
"""
import json
import os
import sys
import wave

from PIL import Image

import orig

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = orig.OUT


def stop(text):
    sys.exit('check.py: ' + text)


def bits(data, width):
    return [[data[y * width + (x >> 3)] >> (7 - (x & 7)) & 1 for x in range(8 * width)] for y in range(len(data) // width)]


def png(name, rows, dark=True):
    im = Image.new('L', (len(rows[0]), len(rows)))
    im.putdata([255 * (v ^ dark) for r in rows for v in r])
    path = os.path.join(OUT, name + '.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


def screen(data):
    return [[data[(y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 | x >> 3] >> (7 - (x & 7)) & 1 for x in range(256)] for y in range(len(data) // 32)]


def unpack(data, name):
    out, at = [], 0
    for size in (4096, 512):
        block = bytearray()
        while data[at]:
            n = data[at]
            block += data[at + 1:at + 1 + (n & 127)] if n & 128 else bytes([data[at + 1]]) * n
            at += 1 + (n & 127) if n & 128 else 2
        at += 1
        if len(block) != size:
            stop('%s has %d bytes in place of %d' % (name, len(block), size))
        out.append(bytes(block))
    if at != len(data):
        stop('%s ends at %d of %d' % (name, at, len(data)))
    return out


def main():
    data = orig.Disk().data
    items = json.load(open(os.path.join(HERE, 'map.json')))
    owner, where, texts, counts = {}, {}, [], {}
    for item in items:
        name, kind = item['id'], item['kind']
        raw = b''
        for p in item['pieces']:
            if p['offset'] + p['length'] > len(data):
                stop(name + ' is outside the file')
            for a in range(p['offset'], p['offset'] + p['length']):
                if a in owner:
                    stop('%s and %s have the byte at %d' % (owner[a], name, a))
                owner[a] = name
            raw += data[p['offset']:p['offset'] + p['length']]
        item['raw'] = raw
        if 'address' in item:
            where[name.split('-')[0], int(item['address'], 16)] = item
        counts[kind] = counts.get(kind, 0) + 1
        if kind == 'bitmap':
            if len(raw) != 1 + item['width_bytes'] * item['height']:
                stop(name + ' has a wrong size')
            png(name, bits(raw[1:], item['width_bytes']))
        elif kind == 'cells':
            png(name, bits(raw, 1))
        elif kind == 'screen':
            png(name, screen(raw[:6144]), False)
        elif kind == 'packed':
            png(name, screen(unpack(raw, name)[0]))
        elif kind == 'voice':
            path = os.path.join(OUT, name + '.wav')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with wave.open(path, 'wb') as w:
                w.setparams((1, 1, 8230, 0, 'NONE', ''))
                w.writeframes(bytes(64 + 128 * (v >> k & 1) for v in raw for k in range(7, -1, -1)))
        elif kind in ('text', 'basic'):
            texts.append('%s: %s' % (name, ''.join(chr(c) if 32 <= c < 127 else '.' for c in raw)))
        elif kind == 'stream':
            end = raw.find(b'\x40')
            if end != len(raw) - 1:
                stop('%s ends at %d of %d' % (name, end, len(raw)))
    for part in ('part1', 'part2'):
        table = [i for i in items if i['id'] == part + '-fighters/table'][0]['raw']
        for n in range(0, len(table), 2):
            to = 0xAB01 + (table[n] | table[n + 1] << 8)
            if (part, to) not in where:
                stop('frame %02x of %s leads to no item' % (n // 2, part))
        table = [i for i in items if i['id'] == part + '-rooms/table'][0]['raw']
        for n in range(0, len(table), 2):
            if (part, table[n] | table[n + 1] << 8) not in where:
                stop('room %d of %s leads to no item' % (n // 2, part))
        scripts = [i for i in items if i['id'] == part + '-rules/scripts'][0]['raw']
        for m in range(1, 0x13):
            if 0xFF not in scripts[16 * m:16 * m + 16]:
                stop('move %02x of %s has no end' % (m, part))
    with open(os.path.join(OUT, 'texts.txt'), 'w') as f:
        f.write('\n'.join(texts) + '\n')
    print(', '.join('%d %s' % (n, k) for k, n in sorted(counts.items())))
    # what is in no item, by the part and the address
    places = {}
    for part in (1, 2):
        orig.use(part)
        places.update({p: (part, a) for a, p in enumerate(orig.SRC) if p >= 0})
    left = sorted(set(range(len(data))) - set(owner), key=lambda a: places.get(a, (0, a)))
    runs = []
    for a in left:
        at = places.get(a, (0, a))
        if runs and runs[-1][0] == at[0] and runs[-1][2] + 1 == at[1]:
            runs[-1][2] = at[1]
            runs[-1][3].append(data[a])
        else:
            runs.append([at[0], at[1], at[1], [data[a]]])
    filler = 0
    for part, a, b, v in runs:
        if set(v) <= {0} or set(v) <= {0xE5} or part == 0 and len(set(v)) == 1:
            filler += len(v)
            continue
        print('not in the map: %s %04x to %04x, %d bytes: %s' % ('part %d' % part if part else 'the file,', a, b, len(v), bytes(v[:12]).hex(' ')))
    print('%d bytes in no item have one value only' % filler)


if __name__ == '__main__':
    main()
