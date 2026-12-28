/* The room with its panel, and what the judge and the points say. */
#include <stdint.h>
#include <arch/zxn.h>

#include "palette/palette.h"
#include "inside.h"
#include "rules/rules.h"

/* The texts of the original. */
#define TEXT_NAMES  0x6EE6      /* red, white and time: 5, 5 and 4 characters */
#define TEXT_BONUS  0x6F00
#define TEXT_WORDS  0x705F      /* 5 characters each */
#define TEXT_PRICES 0x708C      /* 7 each */
#define TEXT_WON    0x718E      /* 32 each */
#define TEXT_LAST   0x74A3
#define TEXT_BOARDS 0x7889      /* 5 each */
#define BUBBLE_MAP  0x70EC
#define LEGS        0xD82E

/* What the panel shows now. 0xFF: nothing. */
/* WORKAROUND(z88dk #3217): an index into an array of a bank warns. So each array here has a
 * pointer, and the code uses that. The plain form is the array alone. */
static uint8_t digits_all[10], clock_all[2], lamps_all[2];
static uint8_t *digits_now = digits_all, *clock_now = clock_all, *lamps_now = lamps_all;

void panel_new(void)
{
    uint8_t n;
    uint8_t *now = digits_now;

    for (n = 0; n != 10; ++n)
        *now++ = 0xFF;
    clock_now[0] = clock_now[1] = lamps_now[0] = lamps_now[1] = 0xFF;
}

void *view_room(void)
{
    static uint8_t colour[2];
    uint8_t n = (part == 2 ? 2 : 0) + game.room;
    const uint8_t *from;

    windows_open();
    ZXN_WRITE_MMU3(PAGE_DATA);
    from = SP_PTR(WINDOW3 + DATA_SHADOW) + 2 * n;
    colour[0] = from[0];
    colour[1] = from[1];
    windows_close();
    sp_pal_9bit_load(RPC_SELECT_SPRITES_PALETTE_0, 15, colour, 1);
    sp_pal_9bit_load(RPC_SELECT_SPRITES_PALETTE_0, 31, colour, 1);
    back_set(PAGE_ROOMS + 6 * game.room);
    back_show(n);
    text_orig(TEXT_NAMES, 0, 1, 5, C_RED_LIGHT | STYLE_FLAT);
    text_orig(TEXT_NAMES + 5, 27, 1, 5, C_TEXT);
    text_orig(TEXT_NAMES + 10, 14, 1, 4, C_TEXT);
    panel_new();
    return 0;
}

static void lamp_put(uint8_t column, uint8_t row, uint8_t colour)
{
    static uint8_t pixels[CELL_SIZE];
    const uint8_t *from = pixels;
    uint8_t *to;
    uint8_t y, k;

    cell_get(CELL_LAMP, pixels);
    windows_open();
    ZXN_WRITE_MMU2(SPO_PAGE_L2);
    to = SP_PTR(WINDOW2 + ((uint16_t)row << 11 | (uint8_t)(column << 3)));
    for (y = 8; y; --y) {
        for (k = 8; k; --k) {
            if (*from != PIC_TRANSPARENT)
                *to = colour + *from - 1;
            ++from;
            ++to;
        }
        to += 256 - 8;
    }
    windows_close();
}

/* The lamps go on from the one under the other two. */
static const uint8_t lamps_places[12] = { 6, 1, 6, 0, 5, 0, 25, 1, 25, 0, 26, 0 };
static const uint8_t *lamps = lamps_places;

void *view_panel(void)
{
    uint8_t n, p, v;
    uint8_t *now = lamps_now;
    const uint8_t *at;

    for (p = 0; p != 2; ++p, ++now) {
        v = game.points[p] & 7;
        if (v == *now)
            continue;
        *now = v;
        at = p ? lamps + 6 : lamps;
        for (n = 0; n != 3; ++n, v >>= 1, at += 2)
            lamp_put(at[0], at[1], v & 1 ? (p ? C_WHITE_ON : C_RED_ON) : C_OFF);
    }
    now = digits_now;
    for (n = 0; n != 10; ++n, ++now)
        if (game.digits[n] != *now) {
            *now = game.digits[n];
            v = n < 5 ? n : 22 + n;
            area_clean(v, 0, 1, 1);
            line[0] = '0' + game.digits[n];
            text_put(v, 0, 1, C_GREEN);
        }
    return 0;
}

void *view_clock(void)
{
    uint8_t n, v;
    uint8_t *now = clock_now;

    for (n = 0; n != 2; ++n, ++now) {
        v = n ? game.ones : game.tens;
        if (v == *now)
            continue;
        *now = v;
        area_clean(15 + n, 2, 1, 1);
        line[0] = v;
        text_put(15 + n, 2, 1, C_TEXT);
    }
    return 0;
}

void *view_judge(void)
{
    static uint8_t map[15];
    uint8_t n;

    orig_copy(map, BUBBLE_MAP + part_shift, 15);
    area_clean(26, 8, 5, 3);
    for (n = 0; n != 15; ++n)
        cell_put(CELL_BUBBLE + map[n], 26 + n % 5, 8 + n / 5);
    text_orig(TEXT_WORDS + part_shift + 5 * view_n, 26, 9, 5, C_BLACK | STYLE_FLAT);
    area_later(26, 8, 5, 3);
    return 0;
}

/* A board for a text, with an edge above and below. */
static void board_put(uint8_t column, uint8_t row, uint8_t w)
{
    uint8_t *to;
    uint16_t n;

    area_fill(column, row, w, 1, C_PANEL);
    windows_open();
    ZXN_WRITE_MMU2(SPO_PAGE_L2 + (row >> 2));
    to = SP_PTR(WINDOW2 + ((uint16_t)(row & 3) << 11 | (uint8_t)(column << 3)));
    for (n = (uint16_t)w << 3; n; --n, ++to) {
        to[0] = C_EDGE;
        to[0x700] = C_EDGE;
    }
    windows_close();
    area_later(column, row, w, 1);
}

void *view_reward(void)
{
    uint8_t w = view_column > 25 ? 32 - view_column : 7;

    area_fill(view_column, 16, w, 1, C_PANEL);
    area_later(view_column, 16, w, 1);
    text_orig(TEXT_PRICES + part_shift + 7 * view_n, view_column, 16, w, C_TEXT);
    return 0;
}

void *view_bonus(void)
{
    board_put(0, 11, 32);
    orig_copy(line, TEXT_BONUS, 32);
    line[9] = line[18] = game.tens;
    line[10] = line[19] = game.ones;
    text_put(0, 11, 32, C_TEXT);
    return 0;
}

void *view_won(void)
{
    board_put(0, 9, 32);
    text_orig(TEXT_WON + part_shift + 32 * view_n, 0, 9, 32, view_n ? C_TEXT : C_RED_LIGHT | STYLE_FLAT);
    return 0;
}

void *view_winner(void)
{
    board_put(0, 19, 32);
    text_orig(TEXT_LAST + part_shift, 12, 19, 6, C_TEXT);
    return 0;
}

/* A leg of the table: a byte is 4 lines. */
static void leg_put(uint16_t from, uint8_t column)
{
    static uint8_t rows[6];
    uint8_t n, k, bits, y;
    uint8_t *to;

    orig_copy(rows, from, 6);
    windows_open();
    for (n = 0; n != 24; ++n) {
        y = 160 + n;
        ZXN_WRITE_MMU2(SPO_PAGE_L2 + (y >> 5));
        to = SP_PTR(WINDOW2 + ((uint16_t)(y & 31) << 8 | (uint8_t)(column << 3)));
        bits = rows[n >> 2];
        for (k = 0; k != 8; ++k, bits <<= 1)
            if (bits & 0x80)
                to[k] = k & 3 ? C_WOOD + 1 : C_WOOD_DARK;
    }
    windows_close();
}

/* The boards and their table stay until the next room. */
void *view_boards(void)
{
    uint8_t n;

    for (n = 22; n != 31; ++n) {
        cell_put(CELL_BOARD, n, 17);
        cell_put(CELL_BOARD + 1, n, 18);
        cell_put(CELL_CLOTH, n, 19);
    }
    leg_put(LEGS, 23);
    leg_put(LEGS + 8, 29);
    return 0;
}

void *view_broken(void)
{
    uint8_t n, w = 3 * view_n;

    area_clean(22, 17, w, 2);
    for (n = 22; n != 22 + w; ++n) {
        cell_put(CELL_BROKEN, n, 17);
        cell_put(CELL_BROKEN + 1, n, 18);
    }
    area_fill(20, 16, 5, 1, C_PANEL);
    text_orig(TEXT_BOARDS + part_shift + 5 * (view_n - 1), 20, 16, 5, C_TEXT);
    return 0;
}
