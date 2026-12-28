/* The title with the best scores, the question for the part, and the flight. */
#include <stdint.h>
#include <arch/zxn.h>

#include "dma/dma.h"
#include "sprite/sprite.h"
#include "inside.h"
#include "rules/rules.h"

/* The texts of the original. */
#define TEXT_BEST    0xD581     /* 15 characters, then rows of a colour, a number and more */
#define TEXT_NOTICE  0xD5D6     /* 128 */
#define TEXT_MENU    0xD765     /* 6 lines of 2 characters for the key and 8 for its use */
#define TEXT_FLIGHT  0xD546     /* 15 columns of 3 characters, the last one first */
#define TEXT_PLACES  0xD953     /* 6 for each room */
#define PLACE_COLUMN 5          /* where the place starts, in columns from the right */

/* ---- The question for the part ---- */

/* main has read the BASIC program of the disk to PAGE_PLAIN. */
#define MENU_LEN 235

void *view_parts(void)
{
    const uint8_t *p = SP_PTR(WINDOW3), *end = p + MENU_LEN;
    uint8_t n = 0, k;

    back_set(PAGE_TITLE);
    back_show(5);
    /* The first three texts in quotes. */
    while (n != 3 && p < end) {
        windows_open();
        ZXN_WRITE_MMU3(PAGE_PLAIN);
        while (p < end && *p != '"')
            ++p;
        ++p;
        for (k = 0; k != 26 && p < end && *p != '"'; ++k)
            line[k] = *p++;
        ++p;
        windows_close();
        text_put(6, n == 0 ? 4 : n == 1 ? 10 : 14, k, n ? C_TEXT : C_GREEN);
        ++n;
    }
    for (;;) {
        k = keys_row(3);
        if (k & 3)
            break;
    }
    part = k & 1 ? 1 : 2;
    while (keys_row(3) & 3)
        ;
    return 0;
}

/* ---- The title ---- */

static void best_put(void)
{
    uint8_t n, k, row = 2;
    uint16_t from = TEXT_BEST + 16;

    for (n = 0; n != BEST_ROWS; ++n) {
        orig_copy(line, from, 13);
        for (k = 0; k != 3; ++k)
            line[3 + k] = best[n].name[k];
        for (k = 0; k != 5; ++k)
            line[8 + k] = best[n].score[k];
        area_clean(9, row, 15, 1);
        text_put(10, row, 13, n == best_new ? C_BUBBLE | STYLE_FLAT : C_GREEN);
        from += 14;
        ++row;
    }
}

void *view_title(void)
{
    static uint8_t was = 0xFF;      /* a name gets its letters: only the table changes */
    uint8_t n;

    if (best_new == 0xFF || was == 0xFF) {
        back_set(PAGE_TITLE);
        back_show(5);
        text_orig(TEXT_BEST, 9, 0, 15, C_TEXT);
        for (n = 0; n != 4; ++n)
            text_orig(TEXT_NOTICE + 32 * n, 0, 20 + n, 32, n ? 31 | STYLE_FLAT : C_TEXT);
    }
    was = best_new;
    best_put();
    return 0;
}

void *view_menu(void)
{
    uint8_t n, column, row;
    uint16_t from = TEXT_MENU;

    for (n = 0; n != 6; ++n) {
        column = n < 3 ? 1 : 22;
        row = 9 + 2 * (n < 3 ? n : n - 3);
        text_orig(from, column, row, 2, C_TEXT);
        area_fill(column + 2, row, 8, 1, C_PANEL);
        text_orig(from + 2, column + 2, row, 8, C_TEXT);
        from += 10;
    }
    return 0;
}

/* ---- The flight ---- */

/* The plane and its banner on 11 x 2 sprites, 176 x 32 pixels, 4 bits each. */
#define ACROSS 11
#define CANVAS_ROW 88
#define S_CLEAR 3
#define S_RED 6
#define S_BLUE 11
#define S_CLOTH 14
#define S_HEM 15

static void dot(uint8_t x, uint8_t y, uint8_t colour)
{
    uint8_t *p = SP_PTR(WINDOW2 + (uint16_t)y * CANVAS_ROW + (x >> 1));

    *p = x & 1 ? (*p & 0xF0) | colour : (*p & 0x0F) | colour << 4;
}

static void canvas_cell(uint8_t cell, uint8_t x, uint8_t y)
{
    static uint8_t pixels[CELL_SIZE];
    const uint8_t *from = pixels;
    uint8_t row, k;

    cell_get(cell, pixels);
    ZXN_WRITE_MMU2(PAGE_PLAIN);
    for (row = 0; row != 8; ++row)
        for (k = 0; k != 8; ++k)
            dot(x + k, y + row, *from++ & 15);
}

static void canvas_letter(uint8_t code, uint8_t x, uint8_t y, uint8_t colour)
{
    const uint8_t *font = SP_PTR(ROM_FONT + (uint16_t)code * 8);
    uint8_t row, k, bits;

    for (row = 0; row != 8; ++row) {
        bits = *font++;
        for (k = 0; k != 8; ++k, bits <<= 1)
            dot(x + k, y + row, bits & 0x80 ? colour : (row == 0 && y == 0) || (row == 7 && y == 16) ? S_HEM : S_CLOTH);
    }
}

static uint8_t tile_all[128], text_all[45];
static uint8_t *tile = tile_all, *text = text_all;      /* WORKAROUND(z88dk #3217): the arrays alone, which warn in a bank */

static void canvas_send(void)
{
    uint8_t n, row, k;
    const uint8_t *from;
    uint8_t *to;

    for (n = 0; n != 2 * ACROSS; ++n) {
        from = SP_PTR(WINDOW2 + (n >= ACROSS ? 16 * CANVAS_ROW : 0) + (n % ACROSS) * 8);
        to = tile;
        for (row = 16; row; --row) {
            for (k = 8; k; --k)
                *to++ = *from++;
            from += CANVAS_ROW - 8;
        }
        sp_spr_4bpp_pattern_upload(SLOT_FLIGHT + n, 1, tile);
    }
}

static void flight_place(int16_t x)
{
    static uint8_t attributes[5 * 2 * ACROSS];
    uint8_t *p = attributes;
    uint8_t n, slot = SLOT_FLIGHT;
    int16_t at;

    for (n = 0; n != 2 * ACROSS; ++n) {
        at = x + 32 + (n % ACROSS) * 16;
        p[0] = (uint8_t)at;
        p[1] = 32 + 64 + (n >= ACROSS ? 16 : 0);
        p[2] = 0x20 | ((uint8_t)(at >> 8) & 1);
        p[3] = (at > 0 && at < 288 ? 0xC0 : 0x40) | slot >> 1;
        p[4] = slot & 1 ? 0xC0 : 0x80;
        p += 5;
        ++slot;
    }
    frame_next();
    attributes_send(attributes, sizeof(attributes));
}

void *view_travel(void)
{
    static uint8_t where[6];
    uint8_t n, k, colour = view_n ? S_BLUE : S_RED;
    int16_t x, part_way = 0;

    back_set(PAGE_SKY);
    back_show(6);
    windows_open();
    ZXN_WRITE_MMU2(PAGE_PLAIN);
    sp_dma_fill(SP_PTR(WINDOW2), 32 * CANVAS_ROW, S_CLEAR << 4 | S_CLEAR);
    orig_copy(text, TEXT_FLIGHT, 45);
    orig_copy(where, TEXT_PLACES + 6 * game.room, 6);
    for (n = 0; n != 6; ++n)
        text[3 * (PLACE_COLUMN - n) + 2] = where[n];
    for (n = 0; n != 15; ++n)
        for (k = 0; k != 3; ++k)
            canvas_letter(text[3 * n + k], (uint8_t)(14 - n) << 3, k << 3, colour);
    for (n = 0; n != 18; ++n)
        canvas_cell(CELL_PLANE + n, 120 + ((n % 6) << 3), (n / 6) << 3);
    canvas_cell(CELL_WHEELS, (uint8_t)152, 24);
    ZXN_WRITE_MMU2(PAGE_PLAIN);
    canvas_send();
    windows_close();
    /* The original goes on by a character in 4344 units of time: 22 of them. */
    ticks = 0;
    for (x = -120; x < 56; ) {
        flight_place(x);
        part_way += frame_time;
        while (part_way >= 543) {
            part_way -= 543;
            ++x;
        }
    }
    flight_place(56);
    return 0;
}
