/* The two fighters and what flies: hardware sprites, and the time of a pass.
 *
 * A picture of a fighter is tiles of 16x16 pixels with 4 bits for a pixel. Pattern RAM has
 * two halves for the fighters. The tiles of the next picture go in the half that is not on
 * the screen, and the attributes of all sprites change together after a frame.
 *
 * The original makes a picture, shows it, and starts the next pass. The time of a pass goes
 * by before its picture. So the places on the screen can slide while the next one waits. */
#include <stdint.h>
#include <arch/zxn.h>
#include <z80.h>

#include "sprite/sprite.h"
#include "game/game.h"
#include "rules/rules.h"

#define SPRITES 36
#define TOP_FIRST 0x40          /* NextReg 0x15: sprite 0 is on top */
#define SLIDE_MOST 32           /* a longer way is a new start, not a move */
#define GROUND 0x27
#define HIDDEN 0x40

/* A fighter on the screen. */
typedef struct {
    frame_t frame;
    int16_t x;                  /* the column of his picture, in pixels */
    int8_t dx, dy;              /* the way that he came in this pass */
    uint8_t y, left, there, mark;
} shown_t;

static shown_t shown[2], coming;
static uint8_t there;           /* 0: the next picture is a new start */
uint8_t tiles_half;             /* 0 or 32: the tiles on the screen */
static uint8_t attributes[5 * SPRITES];
static uint8_t *next;
static uint8_t slide_part, slide_parts;
static int16_t due, paid;       /* the time that the pass still has, and what pass_wait took of it */
static uint8_t drawn_x, drawn_frame, drawn_y, drawn_look;   /* fighter 1, for fighter_ink */
static int16_t fly_x;
static uint8_t fly_y, fly_on, fly_shape;
static int8_t fly_dx;

void fighters_first(void)
{
    ZXN_WRITE_REG(REG_SPRITE_LAYER_SYSTEM, TOP_FIRST | RSLS_LAYER_PRIORITY_SLU | RSLS_SPRITES_VISIBLE);
}

void fighters_hide(void)
{
    sp_spr_hide_all(0, 0);
    there = 0;
    fly_on = 0;
    due = 0;
    paid = 0;
    slide_part = slide_parts = 1;
}

void time_drop(void)
{
    ticks = 0;
    due = 0;
    paid = 0;
}

static void frame_read(shown_t *s, uint8_t n)
{
    uint8_t old = ZXN_READ_MMU3();

    ZXN_WRITE_MMU3(PAGE_DATA);
    s->frame = *(const frame_t *)SP_PTR(WINDOW3 + DATA_FRAMES + (uint16_t)n * FRAME_SIZE);
    ZXN_WRITE_MMU3(old);
}

static void tiles_send(const shown_t *s, uint8_t slot)
{
    uint8_t old = ZXN_READ_MMU3(), n = s->frame.tiles;
    uint8_t tile = (uint8_t)s->frame.first;

    for (; n; --n) {
        ZXN_WRITE_MMU3(PAGE_TILES + (tile >> 6));
        sp_spr_4bpp_pattern_upload(slot, 1, SP_PTR(WINDOW3 + (uint16_t)(tile & 63) * TILE_SIZE));
        ++slot;
        ++tile;
    }
    ZXN_WRITE_MMU3(old);
}

/* The part of a way that is still in front. */
static int8_t ahead(int8_t n)
{
    return n - (int8_t)((int16_t)n * slide_part / slide_parts);
}

static void sprite_add(int16_t x, uint8_t y, uint8_t flags, uint8_t slot)
{
    x += 32;
    next[0] = (uint8_t)x;
    next[1] = y + 32;
    next[2] = flags | ((uint8_t)(x >> 8) & 1);
    next[3] = 0xC0 | slot >> 1;
    next[4] = slot & 1 ? 0xC0 : 0x80;
    next += 5;
}

static void fighter_add(uint8_t who)
{
    const shown_t *s = shown + who;
    const int8_t *at = s->frame.at;
    uint8_t slot = tiles_half + (who ? 16 : 0), n;
    int16_t x = s->x - ahead(s->dx);
    uint8_t y = s->y - ahead(s->dy);

    if (!s->there)
        return;
    for (n = s->frame.tiles; n; --n) {
        if (s->left)
            sprite_add(x + 32 - at[0], y + at[1], who ? 0x18 : 0x08, slot);
        else
            sprite_add(x + at[0], y + at[1], who ? 0x10 : 0, slot);
        at += 2;
        ++slot;
    }
    if (s->mark)
        sprite_add(x + (s->left ? 16 : 8), 184, 0x20, SLOT_MARK);
}

static void sprites_make(void)
{
    next = attributes;
    if (fly_on)
        sprite_add(fly_x - ahead(fly_dx), fly_y, 0x20, SLOT_FLYING + fly_shape);
    fighter_add(game.front);
    fighter_add(game.front ^ 1);
    while (next != attributes + sizeof(attributes)) {
        next[3] = HIDDEN;
        next += 5;
    }
}

void attributes_send(const uint8_t *from, uint8_t n)
{
    IO_SPRITE_SLOT = 0;
    z80_otir((void *)from, __IO_SPRITE_ATTRIBUTE, n);
}

void frame_next(void)
{
    while (!ticks)
        ;
    --ticks;
}

/* Waits while the pass has time, and moves what slides. */
static void spend(void)
{
    while (due > 0) {
        if (slide_part < slide_parts) {
            ++slide_part;
            sprites_make();
            frame_next();
            attributes_send(attributes, sizeof(attributes));
        } else
            frame_next();
        due -= frame_time;
    }
}

/* Ends a slide at once, before the interrupts go off for a sound. */
void fighters_still(void)
{
    if (slide_part >= slide_parts)
        return;
    slide_part = slide_parts;
    sprites_make();
    frame_next();
    attributes_send(attributes, sizeof(attributes));
}

/* What a fighter costs the original in a pass, in units of 64 T-states. test/rules/time.py
 * has the numbers. */
static uint16_t fighter_time(uint8_t p, const frame_t *f)
{
    uint16_t t = f->ink * 11 / 2;

    if (game.look[p])
        return t + f->height * 21U / 8;
    t += 946;
    if (game.x[p] < 48)
        t += (uint16_t)(6 - (game.x[p] >> 3)) * 248;
    return t;
}

#define PASS_TIME 5682

void pass_wait(void)
{
    paid = PASS_TIME + fighter_time(0, &shown[0].frame) + fighter_time(1, &shown[1].frame);
    due += paid;
    spend();
}

/* A place on the screen for fighter p. */
static void place(uint8_t p, shown_t *s)
{
    s->x = game.x[p] & 0xF8;
    s->y = 175 - game.y[p] + 48 - s->frame.height;
    s->left = !game.look[p];
    s->there = game.shown & (p ? 2 : 1);
    s->mark = !p && game.shown == 3 && game.move[0] != MOVE_BOW;
}

void picture(void)
{
    static shown_t second;
    uint8_t p, half = tiles_half ^ 32;
    shown_t *to = &coming, *was = shown;
    int16_t way;

    due -= paid;
    paid = 0;
    due += PASS_TIME;
    for (p = 0; p != 2; ++p) {
        frame_read(to, game.frame[p]);
        due += fighter_time(p, &to->frame);
        tiles_send(to, half + (p ? 16 : 0));
        place(p, to);
        to->dx = to->dy = 0;
        if (there && was->there) {
            way = to->x - was->x;
            if (way > -SLIDE_MOST && way < SLIDE_MOST && to->left == was->left) {
                to->dx = (int8_t)way;
                /* from foot to foot: a frame can be lower than the last one */
                to->dy = (int8_t)(to->y + to->frame.height - was->y - was->frame.height);
            }
        }
        to = &second;
        ++was;
    }
    spend();
    if (view_dirty)
        sp_far16(view_clean, SP_BANK16(BANK_VIEW));
    shown[0] = coming;
    shown[1] = second;
    there = 1;
    tiles_half = half;
    drawn_x = game.x[1];
    drawn_y = game.y[1];
    drawn_frame = game.frame[1];
    drawn_look = game.look[1];
    if (fly_on)
        --fly_on;
    slide_parts = (uint8_t)(7000 / (uint16_t)frame_time);     /* the shortest pass has 7500 */
    slide_part = 1;
    sprites_make();
    frame_next();
    due -= frame_time;
    attributes_send(attributes, sizeof(attributes));
}

void pause_for(uint16_t time)
{
    while (time > 16000) {
        due += 16000;
        spend();
        time -= 16000;
    }
    due += time;
    spend();
}

/* The thing is in the picture until a picture comes with no new place for it. */
void flying_show(uint8_t n, uint8_t column)
{
    const uint8_t *f = LATE(0x72AC) + 4 * n;

    fly_dx = f[2] ? -16 : 16;
    if (!fly_on)
        fly_dx = 0;
    fly_x = (uint16_t)column << 3;
    fly_y = 128 + ((f[0] >> 5) << 3);
    fly_shape = f[3] - (game.fly_count & 1);
    fly_on = 2;
}

uint8_t fighter_ink(uint8_t column, uint8_t row)
{
    uint8_t width, height, i, k, v, old;
    uint16_t at;
    uint8_t y = row << 3, top;
    frame_t *f = &shown[1].frame;

    width = f->width;
    height = f->height;
    top = 175 - drawn_y + 48 - height;
    if (y < top || y >= top + height)
        return 0;
    i = column - (drawn_x >> 3);
    if (!drawn_look)
        i = 5 - i;
    if (i >= width)
        return 0;
    at = 0xAB01 - ORIG_FIRST + 1 + *(const uint16_t *)ORIG(0x6547 + 2 * drawn_frame) + (uint16_t)(y - top) * width + i;
    old = ZXN_READ_MMU3();
    ZXN_WRITE_MMU3(PAGE_ORIG + (uint8_t)(at >> 13));
    v = *SP_PTR(WINDOW3 + (at & 0x1FFF));
    ZXN_WRITE_MMU3(old);
    if (drawn_look)
        return v;
    for (i = 0, k = 8; k; --k) {
        i = i << 1 | (v & 1);
        v >>= 1;
    }
    return i;
}
