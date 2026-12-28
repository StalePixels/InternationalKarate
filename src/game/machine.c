/* The machine for the rules: time, keys, the original's bytes, and the way to bank view. */
#include <stdint.h>
#include <arch/zxn.h>
#include <z80.h>

#include "input/input.h"
#include "game/game.h"
#include "rules/rules.h"

volatile uint8_t ticks;
int16_t frame_time;
uint8_t line[33];
uint8_t view_n, view_column, view_dirty;
uint8_t part;

void frame_isr(void)
{
    ++ticks;
}

uint8_t keys_row(uint8_t row)
{
    return ~z80_inp((uint16_t)(uint8_t)~(1 << row) << 8 | 0xFE) & 0x1F;
}

/* The port has a joystick only in some modes. 0xFF says that there is none. */
uint8_t keys_stick(void)
{
    uint8_t modes = ZXN_READ_REG(REG_PERIPHERAL_1), one = SP_JOY_MODE_1(modes), two = SP_JOY_MODE_2(modes);

    if (one == SP_JOY_KEMPSTON1 || one == SP_JOY_MD1 || two == SP_JOY_KEMPSTON1 || two == SP_JOY_MD1)
        return sp_joy1_read() & 0x1F;
    return 0xFF;
}

void orig_copy(void *to, uint16_t from, uint16_t len)
{
    uint8_t old = ZXN_READ_MMU3(), page;
    uint8_t *p = to;
    const uint8_t *s;

    from -= ORIG_FIRST;
    page = PAGE_ORIG + (uint8_t)(from >> 13);
    ZXN_WRITE_MMU3(page);
    s = SP_PTR(WINDOW3 + (from & 0x1FFF));
    while (len--) {
        *p++ = *s++;
        if ((uint16_t)s == WINDOW3 + 0x2000) {
            s = SP_PTR(WINDOW3);
            ZXN_WRITE_MMU3(++page);
        }
    }
    ZXN_WRITE_MMU3(old);
}

/* ---- The pictures that the rules ask for ---- */

#define VIEW(fn) sp_far16(fn, SP_BANK16(BANK_VIEW))

void room_show(void)
{
    fighters_hide();
    VIEW(view_room);
}

void panel_show(void) { VIEW(view_panel); }
void clock_show(void) { VIEW(view_clock); }
void winner_show(void) { VIEW(view_winner); }
void boards_show(void) { VIEW(view_boards); }

void judge_show(uint8_t say)
{
    view_n = say;
    VIEW(view_judge);
    voice_play(say);
    time_drop();
}

void reward_show(uint8_t n, uint8_t column)
{
    view_n = n;
    view_column = column;
    VIEW(view_reward);
}

/* The original needs its time to write a line of this size. */
void bonus_show(void) { VIEW(view_bonus); }

void won_show(uint8_t who)
{
    view_n = who;
    VIEW(view_won);
}

void boards_broken(uint8_t n)
{
    click();
    view_n = n;
    VIEW(view_broken);
}

void travel_show(uint8_t who)
{
    fighters_hide();
    view_n = who;
    VIEW(view_travel);
}

void title_show(void)
{
    fighters_hide();
    VIEW(view_title);
}

void title_menu(void) { VIEW(view_menu); }

/* A letter or the space. The original takes any key, and most others give a character
 * that nobody can read. */
uint8_t letter_get(void)
{
    static const char keys[8][6] = { " ZXCV", "ASDFG", "QWERT", "     ", "     ", "POIUY", " LKJH", "  MNB" };
    uint8_t row, k, n, down;

    /* the last key must be up first */
    do {
        frame_next();
        for (row = down = 0; row != 8; ++row)
            down |= keys_row(row);
    } while (down);
    for (;;) {
        frame_next();
        for (row = 0; row != 8; ++row) {
            down = keys_row(row);
            for (k = 0, n = 1; k != 5; ++k, n <<= 1)
                if (down & n && (keys[row][k] != ' ' || (row == 7 && !k)))
                    return keys[row][k];
        }
    }
}
