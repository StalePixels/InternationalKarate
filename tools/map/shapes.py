"""The pictures of the original, decoded: rows of 0 and 1, or packed screens."""
import orig

orig.use(1)

FRAME_TABLE, FRAME_BASE = 0x6547, 0xAB01
FRAME_COUNT = 0x2F


def word(a):
    return orig.MEM[a] | orig.MEM[a + 1] << 8


def frame_address(n):
    return FRAME_BASE + word(FRAME_TABLE + 2 * n)


FRAMES = [n for n in range(FRAME_COUNT) if n == 0 or word(FRAME_TABLE + 2 * n)]


def frame_size(n):
    """Width in bytes, and height."""
    head = orig.MEM[frame_address(n)]
    return (head >> 5) + 4, (head & 31) + 17


def frame(n):
    at = frame_address(n) + 1
    w, h = frame_size(n)
    return [[orig.MEM[at + y * w + (x >> 3)] >> (7 - (x & 7)) & 1 for x in range(w * 8)] for y in range(h)]


def unpack(a):
    """A packed block: a count and a byte to repeat, or 0x80 + a count and bytes. 0 ends it. Returns the
    bytes and the address after it."""
    out = bytearray()
    while orig.MEM[a]:
        n = orig.MEM[a]
        if n & 0x80:
            out += orig.MEM[a + 1:a + 1 + (n & 0x7F)]
            a += 1 + (n & 0x7F)
        else:
            out += bytes([orig.MEM[a + 1]]) * n
            a += 2
    return bytes(out), a + 1


# The rooms of both parts: their packed pixels, two thirds of a screen, and colours, 16 rows.
ROOMS = {1: (0xDB42, 0xE9C8), 2: (0xDB42, 0xF2B9, 0xE615)}


def room(part, n):
    orig.use(part)
    pixels, at = unpack(ROOMS[part][n])
    colours, _ = unpack(at)
    return pixels, colours
