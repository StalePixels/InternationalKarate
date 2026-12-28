"""The original disk: its files, and the place of each byte of them."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DISK = os.path.join(ROOT, 'original', 'International Karate.dsk')
BLOCK = 1024


class Disk:
    def __init__(self, path=DISK):
        with open(path, 'rb') as f:
            self.data = f.read()
        self.sectors = []                       # the place of each sector, in the order of the ids
        self.headers = [(0, 256)]               # what is no sector
        at = 256
        for track in range(self.data[0x30] * self.data[0x31]):
            head = self.data[at:at + 256]
            if head[:10] != b'Track-Info':
                raise SystemExit('no track %d' % track)
            self.headers.append((at, 256))
            place, found = at + 256, []
            for n in range(head[21]):
                info = head[24 + 8 * n:32 + 8 * n]
                found.append((info[2], place))
                place += info[6] + 256 * info[7]
            self.sectors += [p for _, p in sorted(found)]
            at += self.data[0x34 + track] * 256
        self.files = {}
        directory = b''.join(self.data[p:p + 512] for p in self.sectors[:4])
        for n in range(0, len(directory), 32):
            entry = directory[n:n + 32]
            if entry[0]:                        # erased, or a text for CAT
                continue
            name = bytes(c & 127 for c in entry[1:12]).decode().strip()
            blocks, size = self.files.get(name, ([], 0))
            self.files[name] = (blocks + [b for b in entry[16:] if b], size + entry[15] * 128)

    def places(self, name):
        """The offset in the disk image of each byte of a file."""
        blocks, size = self.files[name]
        out = []
        for b in blocks:
            for s in (2 * b, 2 * b + 1):
                out += range(self.sectors[s], self.sectors[s] + 512)
        return out[:size]

    def read(self, name):
        return bytes(self.data[p] for p in self.places(name))


FIRST = 0x61C6                  # where a part of the game loads, and runs
OUT = os.path.join(ROOT, 'build', 'map')
MEM = bytearray(65536)          # memory as the running game has it
SRC = [-1] * 65536              # the place in the disk image of each byte of it


def use(part, disk=[]):
    """Puts part 1 or 2 of the game in MEM and SRC."""
    if not disk:
        disk.append(Disk())
    os.makedirs(OUT, exist_ok=True)
    places = disk[0].places('IKC%d' % part)[128:128 + 40000]
    MEM[FIRST:FIRST + 40000] = bytes(disk[0].data[p] for p in places)
    SRC[FIRST:FIRST + 40000] = places
