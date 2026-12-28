/* The bouts, the title and the table of the best scores. */
#include "inside.h"

static void clock_start(void)
{
    game.tick = 0;
    game.ones = '0';
    game.tens = '3';
    if ((game.points[0] | game.points[1]) & 0x10)
        return;
    judge_show(SAY_BEGIN);
}

static void clock_go(void)
{
    if (++game.tick == 14) {
        game.tick = 0;
        if (--game.ones < '0') {
            game.ones = '9';
            if (--game.tens < '0')
                game.ones = game.tens = '0';
        }
    }
    clock_show();
}

static void round_start(void)
{
    bow();
    game.points[0] &= 0xF8;
    game.points[1] &= 0xF8;
    lights();
    clock_start();
}

/* One has two full points. */
static void round_won(void)
{
    uint8_t w = (game.points[1] & 6) >= (game.points[0] & 6), n;

    judge_show(w ? SAY_WHITE : SAY_RED);
    game.points[w ^ 1] = 0;
    game.points[w] = (game.points[w] & 0xF8) + 8;
    /* The original counts 8 for each ten seconds, and 7 for nothing. */
    bonus_show();
    game.add[w] = 2;
    n = (uint8_t)((game.tens - '0') * 8 + 7 + game.ones - '0') | 1;
    for (; n; --n) {
        lights();
        pause_for(TIME(340000UL));
    }
    game.add[w] = 0;
    --game.rounds;
    round_start();
}

/* The one with more points wins the round. The original gives it to the other one. */
static void time_up(void)
{
    uint8_t a, b, w;

    judge_show(SAY_STOP);
    pause_for(LONG_WAIT);
    judge_show(SAY_JUDGE);
    a = game.points[0] & 3;
    b = game.points[1] & 3;
    if (a != b) {
        w = b > a;
        game.points[w ^ 1] += 8;
        pause_for(LONG_WAIT);
        judge_show(w ? SAY_WHITE : SAY_RED);
    }
    --game.rounds;
    pause_for(LONG_WAIT);
    if (!game.rounds) {
        if (!--game.blocks)
            return;
        game.rounds = 3;
    }
    round_start();
}

static void places_first(void)
{
    uint8_t p;

    for (p = 0; p != 2; ++p) {
        game.x[p] = p ? 0xA0 : 0x20;
        game.y[p] = 0x27;
        game.look[p] = p ? 0 : RIGHT;
        game.ask[p] = game.move[p] = game.step[p] = 0;
        game.frame[p] = 0xFF;
    }
    game.front = 0;
    game.shown = 3;
}

static void room_start(void)
{
    room_show();
    pause_for(TIME(500000UL));          /* the original unpacks it */
    lights();
    bow();
    clock_start();
}

/* Fighter w has two rounds. */
static uint8_t bout_won(uint8_t w)
{
    uint8_t p;

    if (game.mode == MODE_DEMO || (game.mode == MODE_ONE && w))
        return OVER_TITLE;
    if (game.laps && game.room == part_rooms - 1) {
        winner_show();
        for (p = 6; p; --p)
            pause_for(LONG_WAIT);
        return OVER_SCORE;
    }
    extra_run(w);
    game.points[w] = (game.points[w] & 0xC0) + 0x40;
    if (++game.room == part_rooms) {
        ++game.laps;
        game.room = 0;
    }
    travel_show(w);
    tune_play(27);
    places_first();
    room_start();
    game.extra ^= 1;
    return OVER_NO;
}

static uint8_t pass(void)
{
    uint8_t p;

    input_read();
    computer();
    walk_go();
    if (game.mode != MODE_DEMO) {
        if (!game.look[0])
            input_turn(0);
        if (game.mode == MODE_TWO && !game.look[1])
            input_turn(1);
    }
    kick_go(0);
    kick_go(1);
    pass_draw();
    sides_keep();
    hits_look();
    if ((game.points[0] & 6) == 6)
        round_won();
    if ((game.points[1] & 6) == 6)
        round_won();
    p = game.points[0] < game.points[1];
    if (game.points[p] & 0x10) {
        p = bout_won(p);
        if (p)
            return p;
        return OVER_NO;
    }
    clock_go();
    if (game.ones == '0' && game.tens == '0')
        time_up();
    if (!game.blocks)
        return OVER_SCORE;
    turns_look();
    /* Key 7 leaves the game. */
    return keys_row(4) & 8 ? OVER_TITLE : OVER_NO;
}

/* ---- The title ---- */

static void best_first(void)
{
    uint16_t from = 0xD590;
    uint8_t n;

    for (n = 0; n != BEST_ROWS; ++n) {
        orig_copy(best[n].name, from + 4, 3);
        orig_copy(best[n].score, from + 9, 5);
        from += 14;
    }
}

/* A score that is better than one in the table takes its row. The lower rows stay, as in
 * the original. */
static void best_enter(const uint8_t *digits)
{
    uint8_t n, i;

    for (n = 0; n != BEST_ROWS; ++n)
        for (i = 0; i != 5; ++i) {
            if (digits[i] + '0' == best[n].score[i])
                continue;
            if (digits[i] + '0' < best[n].score[i])
                break;
            for (i = 0; i != 5; ++i)
                best[n].score[i] = digits[i] + '0';
            best_new = n;
            for (i = 0; i != 3; ++i) {
                title_show();
                best[n].name[i] = letter_get();
            }
            best_new = 0xFF;
            return;
        }
}

/* The better score of the last game can have a name in the table. The computer's cannot. */
static void score_look(void)
{
    uint8_t i, w;

    if (game.mode == MODE_DEMO)
        return;
    for (i = 0; game.digits[i] == game.digits[5 + i]; )
        if (++i == 4)
            return;
    w = game.digits[i] < game.digits[5 + i];
    if (game.mode == MODE_TWO || !w)
        best_enter(game.digits + (w ? 5 : 0));
}

static void game_first(void)
{
    uint8_t *p = (uint8_t *)&game, n, k;
    uint16_t seed = game.seed;
    uint8_t extra = game.extra, tick = game.tick, ones = game.ones, tens = game.tens;

    for (n = sizeof(game); n; --n)
        *p++ = 0;
    game.seed = seed;
    game.extra = extra;
    game.tick = tick;                   /* the clock stands where it was until the first bow is over */
    game.ones = ones;
    game.tens = tens;
    game.rounds = game.blocks = 3;
    places_first();
    title_show();
    title_menu();
    tune_play(0);
    game.mode = MODE_DEMO;
    do {
        k = keys_row(3);
        if (k & 1)
            game.mode = MODE_ONE;
        if (k & 2)
            game.mode = MODE_TWO;
    } while (!(keys_row(1) & 0x10));
    stick_there = keys_stick() == 0;
}

void *rules_run(void)
{
    uint8_t over;

    game.seed = ORIG(0x6754)[0] | (uint16_t)ORIG(0x6754)[1] << 8;
    game.extra = 0;
    best_first();
    for (;;) {
        game_first();
        room_start();
        do
            over = pass();
        while (over == OVER_NO);
        if (over == OVER_SCORE)
            score_look();
    }
}
