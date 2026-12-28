/* What the game makes from the original's bytes and its own masks: the pictures behind the
 * title and the flight at the start, and the rest when the part is known.
 * tools/pack_game.py makes the same plain forms. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>

#include "file/file.h"
#include "sprite/sprite.h"
#include "inside.h"
#include "rules/rules.h"

#define FRAME_TABLE 0x6547
#define FRAME_BASE  0xAB01
#define JUDGE       0xA301      /* 19 cells: 1, 3 and 3 times 5 */
#define MOVED       0x6F2A      /* part 2 has the bytes from here to the next address later */
#define MOVED_END   0x7903

/* A frame with one bit for each pixel. Tiles can start before it and end after it. */
#define INK_ROW  12
#define INK_LEFT 0
#define INK_ROWS 48

/* WORKAROUND(z88dk #3217): an index into an array of a bank warns. So each array here has a
 * pointer, and the code uses that. The plain form is the array alone. */
static const uint8_t pairs_all[4] = { 0x00, 0x0F, 0xF0, 0xFF };
static const uint8_t *pairs = pairs_all;
static uint8_t tile_all[128], pixels_all[2 * CELL_SIZE], eight_all[8];
static uint8_t *tile_now = tile_all, *pixels = pixels_all, *eight = eight_all;
static frame_t frame_all;
static frame_t *frame_now = &frame_all;

static uint8_t ink_all[INK_ROW * INK_ROWS];
static uint8_t *ink = ink_all;
static const uint16_t rooms[2][3] = { { 0xDB42, 0xE9C8, 0 }, { 0xDB42, 0xF2B9, 0xE615 } };

/* Reads from data/game.bin to pages, 8K each. */
static uint8_t own_read(uint32_t at, uint8_t page, uint32_t size)
{
    uint16_t n;
    uint8_t ok = 1;

    if (sp_nex_data_seek(at - GAME_SIZE))
        return 0;
    while (size) {
        n = size > 8192 ? 8192 : (uint16_t)size;
        ZXN_WRITE_MMU3(page);
        ok &= sp_nex_data_read(SP_PTR(WINDOW3), n) == n;
        size -= n;
        ++page;
    }
    return ok;
}

void *load_first(void)
{
    uint8_t ok;

    windows_open();
    ok = own_read(PLACE_TITLE, PAGE_TITLE, 2 * ROOM_SIZE) && own_read(PLACE_DATA, PAGE_DATA, DATA_SIZE);
    windows_close();
    return (void *)(uint16_t)!ok;
}

/* ---- The rooms ---- */

static const uint8_t *packed;
static uint8_t packed_page;

/* The next byte of the original. The stream is in MMU3. */
static uint8_t packed_next(void)
{
    uint8_t v = *packed++;

    if ((uint16_t)packed == WINDOW3 + 0x2000) {
        packed = SP_PTR(WINDOW3);
        ZXN_WRITE_MMU3(++packed_page);
    }
    return v;
}

/* The room's pixels to PAGE_PLAIN, 32 bytes to a line, and the judge over them. */
static void room_plain(uint16_t from)
{
    const uint8_t *cell;
    uint8_t n, v = 0, row, column, i;
    uint16_t at = 0, size;
    uint8_t *to;

    from -= ORIG_FIRST;
    packed_page = PAGE_ORIG + (uint8_t)(from >> 13);
    packed = SP_PTR(WINDOW3 + (from & 0x1FFF));
    ZXN_WRITE_MMU3(packed_page);
    ZXN_WRITE_MMU2(PAGE_PLAIN);
    memset(SP_PTR(WINDOW2), 0, 6144);
    while ((n = packed_next()) != 0) {
        size = n & 0x80;
        n &= 0x7F;
        if (!size)
            v = packed_next();
        for (; n; --n) {
            if (size)
                v = packed_next();
            /* the order of the lines on a Spectrum's screen */
            *SP_PTR(WINDOW2 + ((at & 0x1800) | (at & 0x00E0) << 3 | (at & 0x0700) >> 3 | (at & 31))) = v;
            ++at;
        }
    }
    ZXN_WRITE_MMU3(PAGE_ORIG);
    row = 12;
    column = 28;
    for (i = 0; i != 19; ++i) {
        orig_copy(eight, JUDGE + 8 * i, 8);
        to = SP_PTR(WINDOW2 + ((uint16_t)row << 8) + column);
        cell = eight;
        for (n = 8; n; --n) {
            *to = *cell++;
            to += 32;
        }
        ++column;
        if (i == 0) {
            row = 13;
            column = 27;
        } else if (i == 3 || i == 8 || i == 13) {
            ++row;
            column = 26;
        }
    }
}

/* The mask of 8K of a room is in the page: puts the original's ink under it. */
static void room_mask(uint8_t page, const uint8_t *plain)
{
    uint8_t *p = SP_PTR(WINDOW3);
    uint16_t n;
    uint8_t bits, k;

    ZXN_WRITE_MMU3(page);
    for (n = 1024; n; --n) {
        bits = *plain++;
        if (!bits) {
            p += 8;
            continue;
        }
        for (k = 8; k; --k) {
            if (bits & 0x80)
                *p = ~*p;
            bits <<= 1;
            ++p;
        }
    }
}

/* ---- The fighters and the cells ---- */

static uint8_t frame_width, frame_height;

static void frame_plain(uint8_t n)
{
    static uint8_t head;
    static uint16_t at;
    uint8_t y;

    orig_copy(&at, FRAME_TABLE + 2 * n, 2);
    at += FRAME_BASE;
    orig_copy(&head, at, 1);
    ++at;
    frame_width = (head >> 5) + 4;
    frame_height = (head & 31) + 17;
    memset(ink, 0, INK_ROW * INK_ROWS);
    for (y = 0; y != frame_height; ++y) {
        orig_copy(ink + (uint16_t)y * INK_ROW, at, frame_width);
        at += frame_width;
    }
}

/* The mask of a tile is at p: puts the ink under it. */
static void tile_mask(uint8_t *p, int8_t x, int8_t y)
{
    const uint8_t *from;
    uint8_t row, k, i, shift = x & 7, byte = (uint8_t)x >> 3;
    uint8_t three[3];
    const uint8_t *pair = pairs;
    uint16_t bits;

    for (row = 16; row; --row, ++y) {
        if (y < 0 || (uint8_t)y >= frame_height) {
            p += 8;
            continue;
        }
        from = ink + (uint16_t)(uint8_t)y * INK_ROW + byte;
        for (i = 0; i != 3; ++i)
            three[i] = byte + i < INK_ROW ? from[i] : 0;
        bits = (uint16_t)three[0] << 8 | three[1];
        if (shift)
            bits = bits << shift | three[2] >> (8 - shift);
        for (k = 8; k; --k) {
            *p++ ^= pair[(uint8_t)(bits >> 14)];
            bits <<= 2;
        }
    }
}

static void frame_tiles(uint8_t n)
{
    const int8_t *at = frame_now->at;
    uint8_t i, tile;

    ZXN_WRITE_MMU3(PAGE_DATA);
    *frame_now = *(const frame_t *)SP_PTR(WINDOW3 + DATA_FRAMES + (uint16_t)n * FRAME_SIZE);
    tile = (uint8_t)frame_now->first;
    if (n && !tile)
        return;                     /* a number with no picture of its own */
    frame_plain(n);
    for (i = frame_now->tiles; i; --i) {
        ZXN_WRITE_MMU3(PAGE_TILES + (tile >> 6));
        tile_mask(SP_PTR(WINDOW3 + (uint16_t)(tile & 63) * TILE_SIZE), at[0], at[1]);
        at += 2;
        ++tile;
    }
}

/* Where the cells are, and how many. */
typedef struct {
    uint16_t at;
    uint8_t n;
} cells_t;
static const cells_t cells_all[] = { { 0x70C4, 5 }, { 0x6EDE, 1 }, { 0x726A, 8 }, { 0xD816, 3 }, { 0xD83E, 2 }, { 0xD4AE, 18 }, { 0xD53E, 1 } };

static const cells_t *cells = cells_all;

static void cells_make(void)
{
    const cells_t *c = cells;
    const uint8_t *b;
    uint8_t *p = SP_PTR(WINDOW3);
    uint8_t v;
    uint8_t i, n, y, k;
    uint16_t at;

    ZXN_WRITE_MMU3(PAGE_DATA);
    for (i = 0; i != sizeof(cells_all) / sizeof(cells_t); ++i) {
        at = c->at;
        if (at >= MOVED && at < MOVED_END)
            at += part_shift;
        for (n = c->n; n; --n) {
            orig_copy(eight, at, 8);
            at += 8;
            b = eight;
            for (y = 8; y; --y) {
                v = *b++;
                for (k = 8; k; --k) {
                    if (v & 0x80)
                        *p = ~*p;
                    v <<= 1;
                    ++p;
                }
            }
        }
        ++c;
    }
}

/* The things that fly and the mark of player 1, as sprites of 16x16 with the cells at the top. */
static void things_send(void)
{
    uint8_t n, y, k, bits;
    const uint8_t *a;
    uint8_t *p;

    for (n = 0; n != 5; ++n) {
        memset(tile_now, 0x33, 128);
        p = tile_now;
        if (n == 4) {
            a = SP_PTR(ROM_FONT + 8 * '^');
            for (y = 0; y != 8; ++y) {
                bits = a[y];
                for (k = 0; k != 4; ++k, bits <<= 2)
                    p[k] = (bits & 0x80 ? 0x60 : 0x30) | (bits & 0x40 ? 0x06 : 0x03);
                p += 8;
            }
        } else {
            cell_get(CELL_FLYING + 2 * n, pixels);
            cell_get(CELL_FLYING + 2 * n + 1, pixels + CELL_SIZE);
            a = pixels;
            for (y = 0; y != 8; ++y) {
                for (k = 0; k != 4; ++k) {
                    p[k] = a[2 * k] << 4 | (a[2 * k + 1] & 15);
                    p[4 + k] = a[CELL_SIZE + 2 * k] << 4 | (a[CELL_SIZE + 2 * k + 1] & 15);
                }
                p += 8;
                a += 8;
            }
        }
        sp_spr_4bpp_pattern_upload(SLOT_FLYING + n, 1, tile_now);
    }
}

void *load_part(void)
{
    uint8_t n, k, ok;

    part_rooms = part == 2 ? 3 : 2;
    part_shift = part == 2 ? 6 : 0;
    if (load_group(part == 2 ? GROUP_TWO : GROUP_ONE) != SPO_OK)
        return (void *)1;
    windows_open();
    /* All reads first: a file call needs the system variables in MMU2. */
    ok = own_read((part == 2 ? 2 : 0) * ROOM_SIZE, PAGE_ROOMS, part_rooms * ROOM_SIZE) &&
        own_read(PLACE_TILES, PAGE_TILES, (uint32_t)TILE_COUNT * TILE_SIZE);
    if (ok) {
        for (n = 0; n != part_rooms; ++n) {
            room_plain(rooms[part - 1][n]);
            for (k = 0; k != 6; ++k)
                room_mask(PAGE_ROOMS + 6 * n + k, SP_PTR(WINDOW2) + (uint16_t)k * 1024);
        }
        for (n = 0; n != FRAME_COUNT; ++n)
            frame_tiles(n);
        cells_make();
        things_send();
    }
    windows_close();
    return (void *)(uint16_t)!ok;
}
