/* The two extra scenes after a bout: things that fly, and the boards. Fighter 1 is the
 * one in the picture, for each player. */
#include "inside.h"

#define FLYING 0x72AC           /* 4 bytes for each: a place on the screen, the way, the shape */

static uint8_t *extra_add;

/* The next place of the thing that flies. Returns not 0 when it hits. */
static uint8_t flying_go(void)
{
    const uint8_t *f;
    uint8_t column, row, n;

    n = ++game.fly_count & 15;
    if (!n) {
        game.fly_count += 3;
        --game.fly_left;
        return 0;
    }
    f = LATE(FLYING) + 4 * game.fly_left;
    column = f[0] & 31;
    row = 16 + (f[0] >> 5);
    n = 2 * (n - 2);
    if (f[2])
        column -= n;
    else
        column += n;
    /* The original adds the two bytes that are there, on the top line only. */
    n = fighter_ink(column, row) + fighter_ink(column + 1, row);
    flying_show(game.fly_left, column);
    return n;
}

static void ask_any(void)
{
    input_read();
    game.ask[1] = game.keys ? game.keys : game.stick;
}

static void flying_run(void)
{
    do {
        ask_any();
        sides_keep();
        pass_draw();
        if (flying_go())
            return;
        if ((game.fly_count & 15) == 14) {
            /* The original leaves the 500 there: they count again with each later look at the
             * scores, until the fighter's next hit. */
            *extra_add = 4;
            lights();
            pass_draw();
            pass_draw();
        }
    } while (game.fly_left);
}

static void boards_break(void)
{
    uint8_t n;

    if (game.x[1] >= 0x90)
        return;
    n = ((game.x[1] >> 3) & 3) | 1;
    boards_broken(n);
    for (; n; --n)
        lights();
}

static void boards_run(void)
{
    uint8_t n;

    game.look[0] = game.look[1] = RIGHT;
    game.x[0] = game.x[1] = 0x20;
    game.y[0] = game.y[1] = 0x27;
    boards_show();
    do {
        ask_any();
        n = game.ask[1];
        if (n != MOVE_RIGHT && n != MOVE_LEFT && n != MOVE_FLY)
            n = MOVE_NONE;
        game.ask[1] = n;
        game.ask[0] = MOVE_NONE;
        kick_go(1);
        walk_go();
        sides_keep();
        game.move[0] = game.move[1];
        pass_draw();
    } while (game.move[1] != MOVE_FLY);
    if (game.x[1] >= 0x68)
        boards_break();
    for (n = 5; n; --n) {
        kick_go(1);
        sides_keep();
        game.move[0] = game.move[1];
        pass_draw();
    }
    pause_for(LONG_WAIT);
}

void extra_run(uint8_t who)
{
    uint8_t p;

    extra_add = game.add + who;
    game.shown = 2;
    for (p = 0; p != 2; ++p) {
        game.x[p] = 0x64;
        game.y[p] = 0x27;
        game.move[p] = MOVE_NONE;
        game.step[p] = 0;
    }
    won_show(who);
    tune_play(27);
    game.fly_left = FLY_COUNT;
    game.fly_count = 15;
    if (game.extra)
        boards_run();
    else
        flying_run();
    bow();
    pause_for(LONG_WAIT);
}
