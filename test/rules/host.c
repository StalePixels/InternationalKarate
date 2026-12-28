/* The rules of src/rules on this computer. The same arguments and the same log as
 * original.c, without the times. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rules/rules.h"
#include "plan.h"

static uint8_t memory[65536];
const uint8_t *orig_mem = memory;
static int passes, kempston = 1;

/* When the options wait and no key comes, the run ends. */
uint8_t keys_row(uint8_t row)
{
    static int reads, last;

    if (pass != last) {
        last = pass;
        reads = 0;
    }
    if (++reads > 1000)
        exit(0);
    return down(row);
}
uint8_t keys_stick(void) { return kempston ? down(8) : 0xFF; }

static uint8_t *place(int a)
{
    switch (a) {
    case 0x61C8: return game.x; case 0x61C9: return game.y; case 0x61CA: return game.x + 1; case 0x61CB: return game.y + 1;
    case 0x61D4: return game.look; case 0x61D5: return game.look + 1;
    case 0x61DA: return game.move; case 0x61DB: return game.move + 1; case 0x61DC: return game.step; case 0x61DD: return game.step + 1;
    case 0x684D: return game.points; case 0x684E: return game.points + 1;
    case 0x6754: return (uint8_t *)&game.seed; case 0x6755: return (uint8_t *)&game.seed + 1;
    }
    if (a >= 0x68A0 && a < 0x68AA) return game.digits + a - 0x68A0;
    a -= part_shift;
    switch (a) {
    case 0x6FAA: return &game.tick; case 0x6FAB: return &game.ones; case 0x6FAC: return &game.tens;
    case 0x6FE3: return &game.rounds; case 0x6FE4: return &game.blocks; case 0x7366: return &game.extra;
    }
    a += part_shift;
    if (a == 0x6F20) return &game.room;
    if (a == 0x6F21) return &game.laps;
    printf("no place for %04x\n", a);
    exit(1);
}

static uint8_t drawn_x, drawn_y;        /* fighter 1, as he is on the screen */

void picture(void)
{
    const plan_t *k;
    int i;

    drawn_x = game.x[1];
    drawn_y = game.y[1];
    printf("D %d x=%02x%02x%02x%02x look=%02x%02x ask=%02x%02x move=%02x%02x step=%02x%02x frame=%02x%02x shown=%02x points=%02x%02x digits=",
        ++pass, game.x[0], game.y[0], game.x[1], game.y[1], game.look[0], game.look[1], game.ask[0], game.ask[1],
        game.move[0], game.move[1], game.step[0], game.step[1], game.frame[0], game.frame[1], game.shown, game.points[0], game.points[1]);
    for (i = 0; i != 10; ++i)
        printf("%x", game.digits[i]);
    printf(" clock=%02x%02x%02x rounds=%02x%02x room=%02x%02x\n", game.tick, game.ones, game.tens, game.rounds, game.blocks, game.room, game.laps);
    if (pass >= passes)
        exit(0);
    for (k = plan_pokes; k->from >= 0; ++k)
        if (k->from == pass)
            *place(k->to) = k->row;
}

uint8_t fighter_ink(uint8_t column, uint8_t row)
{
    int f = game.frame[1], left = drawn_x >> 3, line = row * 8, top = 175 - drawn_y;
    const uint8_t *p = memory + 0xAB01 + memory[0x6547 + 2 * f] + memory[0x6548 + 2 * f] * 256;
    int width = (p[0] >> 5) + 4, height = (p[0] & 31) + 17, i, v, k;

    line -= top + 48 - height;
    if (line < 0 || line >= height)
        return 0;
    i = column - left;
    if (game.look[1])
        return i >= 0 && i < width ? p[1 + line * width + i] : 0;
    i = 5 - i;
    if (i < 0 || i >= width)
        return 0;
    v = p[1 + line * width + i];
    for (k = i = 0; k != 8; ++k)
        i |= (v >> k & 1) << (7 - k);
    return i;
}

void orig_copy(void *to, uint16_t from, uint16_t len) { memcpy(to, memory + from, len); }
void judge_show(uint8_t say) { printf("J %d\n", say); }
void tune_play(uint8_t notes) { if (!notes) { ++waits; printf("K\n"); if (waits > 20) exit(0); } }
void winner_show(void) { printf("W\n"); }
void travel_show(uint8_t who) { printf("F %d\n", game.room); }
void title_show(void)
{
    int n;
    printf("T ");
    for (n = 0; n != BEST_ROWS; ++n)
        printf("%.3s%.5s", best[n].name, best[n].score);
    printf("\n");
}
uint8_t letter_get(void) { return 'G'; }
void pause_for(uint16_t time) {}
void room_show(void) {}
void panel_show(void) {}
void clock_show(void) {}
void reward_show(uint8_t n, uint8_t column) { printf("X %d %d\n", n, column); }
void bonus_show(void) {}
void won_show(uint8_t who) { printf("R %d\n", who); }
void flying_show(uint8_t n, uint8_t column) {}
void boards_show(void) {}
void boards_broken(uint8_t n) { printf("S %d\n", n); }
void title_menu(void) {}
void hit_noise(void) {}

int main(int argc, char **argv)
{
    FILE *f = fopen(argv[1], "rb");

    fread(memory, 1, 16384, f);
    fclose(f);
    f = fopen(argv[2], "rb");
    fread(memory + 0x61C6, 1, 40000, f);
    fclose(f);
    plan_open(argv[3], argv[4]);
    passes = atoi(argv[5]);
    kempston = !(argc > 6 && strchr(argv[6], 'n'));
    part_shift = memory[0x70FB] != 0xC5 ? 6 : 0;
    part_rooms = part_shift ? 3 : 2;
    rules_run();
}
