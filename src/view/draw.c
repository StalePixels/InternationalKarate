/* Layer 2: a picture behind everything, and what changes on it. The windows are MMU2 for
 * the screen and MMU3 for the picture behind. */
#include <stdint.h>
#include <arch/zxn.h>

#include "dma/dma.h"
#include "layer2/layer2.h"
#include "palette/palette.h"
#include "inside.h"

#define LATER_MOST 6

static uint8_t old2, old3, back_page;
static struct {
    uint8_t column, row, w, h;
} later[LATER_MOST];

void windows_open(void)
{
    old2 = ZXN_READ_MMU2();
    old3 = ZXN_READ_MMU3();
}

void windows_close(void)
{
    ZXN_WRITE_MMU2(old2);
    ZXN_WRITE_MMU3(old3);
}

void back_set(uint8_t page)
{
    back_page = page;
    view_dirty = 0;
}

void back_show(uint8_t colours)
{
    uint8_t n;

    windows_open();
    sp_l2_hide();
    ZXN_WRITE_MMU3(PAGE_DATA);
    sp_pal_9bit_load(RPC_SELECT_LAYER_2_PALETTE_0, 0, SP_PTR(WINDOW3 + DATA_COMMON), 32);
    sp_pal_9bit_load(RPC_SELECT_LAYER_2_PALETTE_0, 32, SP_PTR(WINDOW3 + DATA_COLOURS + (uint16_t)colours * (2 * ROOM_COLOURS)), ROOM_COLOURS);
    for (n = 0; n != 6; ++n) {
        ZXN_WRITE_MMU2(SPO_PAGE_L2 + n);
        ZXN_WRITE_MMU3(back_page + n);
        sp_dma_copy(SP_PTR(WINDOW3), SP_PTR(WINDOW2), 8192);
    }
    sp_l2_show();
    windows_close();
}

/* The row of characters on the screen and in the picture. Returns the place in a window. */
static uint16_t row_open(uint8_t column, uint8_t row)
{
    ZXN_WRITE_MMU2(SPO_PAGE_L2 + (row >> 2));
    ZXN_WRITE_MMU3(back_page + (row >> 2));
    return (uint16_t)(row & 3) << 11 | (uint8_t)(column << 3);
}

void area_clean(uint8_t column, uint8_t row, uint8_t w, uint8_t h)
{
    uint8_t y;
    uint16_t at;

    if (column + w > 32)
        w = 32 - column;
    windows_open();
    for (; h; --h, ++row) {
        at = row_open(column, row);
        for (y = 8; y; --y) {
            sp_dma_copy(SP_PTR(WINDOW3 + at), SP_PTR(WINDOW2 + at), (uint16_t)w << 3);
            at += 256;
        }
    }
    windows_close();
}

void area_fill(uint8_t column, uint8_t row, uint8_t w, uint8_t h, uint8_t colour)
{
    uint8_t y;
    uint16_t at;

    windows_open();
    for (; h; --h, ++row) {
        at = row_open(column, row);
        for (y = 8; y; --y) {
            sp_dma_fill(SP_PTR(WINDOW2 + at), (uint16_t)w << 3, colour);
            at += 256;
        }
    }
    windows_close();
}

void area_later(uint8_t column, uint8_t row, uint8_t w, uint8_t h)
{
    uint8_t n;

    for (n = 0; n != view_dirty; ++n)
        if (later[n].column == column && later[n].row == row && later[n].w == w)
            return;
    if (view_dirty == LATER_MOST)
        view_clean();
    later[view_dirty].column = column;
    later[view_dirty].row = row;
    later[view_dirty].w = w;
    later[view_dirty].h = h;
    ++view_dirty;
}

void *view_clean(void)
{
    uint8_t n;

    for (n = 0; n != view_dirty; ++n)
        area_clean(later[n].column, later[n].row, later[n].w, later[n].h);
    view_dirty = 0;
    return 0;
}

/* The letters have a shadow down and to the right, but black ones have none. What is under them stays. */
void text_put(uint8_t column, uint8_t row, uint8_t n, uint8_t style)
{
    const uint8_t *text = line, *font;
    uint8_t *to;
    uint8_t y, k, bits, above, colour;
    uint16_t at;

    windows_open();
    at = row_open(column, row);
    for (; n; --n) {
        font = SP_PTR(ROM_FONT + (uint16_t)*text++ * 8);
        above = 0;
        colour = style & 0x7F;
        for (y = 0; y != 8; ++y) {
            to = SP_PTR(WINDOW2 + at + ((uint16_t)y << 8));
            bits = *font++;
            for (k = 8; k; --k) {
                if (bits & 0x80)
                    *to = colour;
                else if (above & 0x80 && style != (C_BLACK | STYLE_FLAT))
                    *to = C_SHADOW;
                bits <<= 1;
                above <<= 1;
                ++to;
            }
            above = font[-1] >> 1;
            if (!(style & STYLE_FLAT))
                ++colour;
        }
        at += 8;
        if (!(at & 0xFF))
            break;                  /* the right edge */
    }
    windows_close();
}

void text_orig(uint16_t from, uint8_t column, uint8_t row, uint8_t n, uint8_t style)
{
    orig_copy(line, from, n);
    text_put(column, row, n, style);
}

void cell_get(uint8_t cell, uint8_t *to)
{
    const uint8_t *from = SP_PTR(WINDOW3 + (uint16_t)cell * CELL_SIZE);
    uint8_t n;

    windows_open();
    ZXN_WRITE_MMU3(PAGE_DATA);
    for (n = CELL_SIZE; n; --n)
        *to++ = *from++;
    windows_close();
}

void cell_put(uint8_t cell, uint8_t column, uint8_t row)
{
    static uint8_t pixels[CELL_SIZE];
    const uint8_t *from = pixels;
    uint8_t *to;
    uint8_t y, k;

    cell_get(cell, pixels);
    windows_open();
    to = SP_PTR(WINDOW2 + row_open(column, row));
    for (y = 8; y; --y) {
        for (k = 8; k; --k) {
            if (*from != PIC_TRANSPARENT)
                *to = *from;
            ++from;
            ++to;
        }
        to += 256 - 8;
    }
    windows_close();
}
