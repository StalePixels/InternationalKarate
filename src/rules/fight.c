/* The fighters: scripts, ways, hits and scores. */
#include "inside.h"

#define ATTACKS     0x6AE0      /* 9 frames that can hit */
#define ATTACK_ROWS 0x6AEA      /* a row of 10 bytes for each, the last frame first */
#define ATTACK_SAME 0x50        /* further on: the rows for a hit in the back */

/* The next picture of a fighter's script. */
static void script_go(uint8_t p)
{
    uint8_t f;

    if (!game.move[p]) {
        game.move[p] = game.ask[p];
        if (!game.move[p])
            return;
    }
    f = SCRIPT(game.move[p], 1 + game.step[p]);
    if (f == 0xFF) {
        game.move[p] = MOVE_NONE;
        game.step[p] = 0;
        return;
    }
    game.frame[p] = f;
    ++game.step[p];
}

/* The way of a jump and of both somersaults. It counts from the next picture on. */
static void jump_go(uint8_t p)
{
    const uint8_t *way;

    switch (game.move[p]) {
    case MOVE_JUMP: way = ORIG(0x6632); break;
    case MOVE_OVER_L: way = ORIG(0x6620); break;
    case MOVE_OVER_R: way = ORIG(0x6610); break;
    default: return;
    }
    way += 2 * (uint8_t)(game.step[p] - 1);
    game.x[p] += way[0];
    game.y[p] += way[1];
}

/* One picture of both. */
void pass_draw(void)
{
    script_go(0);
    script_go(1);
    picture();
    jump_go(0);
    jump_go(1);
}

void sides_keep(void)
{
    uint8_t p;

    for (p = 0; p != 2; ++p) {
        if (game.x[p] < 0x18)
            game.x[p] = 0x18;
        if (game.x[p] > 0xB6)
            game.x[p] = 0xB6;
    }
}

/* The way of the flying kick. */
void kick_go(uint8_t p)
{
    const uint8_t *way;

    if (game.move[p] != MOVE_FLY)
        return;
    way = LATE(0x775F) + 2 * game.step[p];
    game.x[p] += game.look[p] ? way[0] : -way[0];
    game.y[p] += way[1];
}

/* Who walks back has a script of his own, further on in the row. The original looks at one
 * fighter only: when both walk, it finds fighter 0 each time. */
static void walk_back(void)
{
    uint8_t p;

    for (p = 0; p != 2; ++p) {
        if (game.move[p] != MOVE_RIGHT && game.move[p] != MOVE_LEFT)
            continue;
        if ((game.move[p] == MOVE_RIGHT) != (game.look[p] != 0) && game.step[p] == 1)
            game.step[p] = 5;
        return;
    }
}

void walk_go(void)
{
    uint8_t p;

    for (p = 0; p != 2; ++p) {
        if (game.move[p] != MOVE_RIGHT && game.move[p] != MOVE_LEFT)
            continue;
        if (game.step[p] == 1)
            game.x[p] += game.move[p] == MOVE_RIGHT ? 8 : -8;
        walk_back();
    }
}

/* Frame 0x17 turns a fighter round, but not in the spin. When both turn in one pass, the
 * original turns fighter 0 only. */
void turns_look(void)
{
    uint8_t p;

    for (p = 0; p != 2; ++p)
        if (game.move[p] != MOVE_SPIN && game.frame[p] == 0x17) {
            game.look[p] = ~game.look[p];
            return;
        }
}

/* To the places at the start, and a bow. */
void bow(void)
{
    uint8_t n;

    game.x[0] = 0x20;
    game.y[0] = 0x27;
    game.x[1] = 0xA0;
    game.y[1] = 0x27;
    game.step[0] = game.step[1] = 0;
    game.look[0] = RIGHT;
    game.look[1] = 0;
    game.move[0] = game.move[1] = MOVE_BOW;
    for (n = 12; n; --n)
        pass_draw();
}

/* Adds to a digit. A digit of 9 or more becomes 0 and counts 1 for the next: the
 * original's scores have no 9, and lose what is above it. */
static void digit_add(uint8_t at, uint8_t n)
{
    for (;;) {
        n += game.digits[at];
        if (n < 9) {
            game.digits[at] = n;
            return;
        }
        game.digits[at] = 0;
        if (!at)
            return;
        --at;
        n = 1;
    }
}

/* Shows the lights and the scores, and adds what waits to the scores: 5000, 100 or 500. */
void lights(void)
{
    uint8_t p, n, first = 0;

    for (p = 0; p != 2; ++p) {
        n = game.add[p];
        if (n) {
            if (n & 1)
                digit_add(first + 1, 5);
            else
                digit_add(first + 2, n & 2 ? 1 : 5);
        }
        first = 5;
    }
    panel_show();
    pause_for(LIGHTS_TIME);
}

/* The fall of the one who is hit. All stands still first, longer for a full point. He goes 8
 * to the right, or 16 to the left, twice. */
static void fall(uint8_t p, uint8_t move, uint8_t step, uint8_t half)
{
    uint8_t n;

    pause_for(half ? TIME(27000UL) : TIME(809000UL));
    game.ask[0] = MOVE_NONE;
    game.move[p] = move;
    game.step[p] = step;
    for (n = 3; ; ) {
        sides_keep();
        kick_go(0);
        kick_go(1);
        pass_draw();
        if (!--n)
            break;
        game.x[p] += p ? 8 : -16;
    }
    hit_noise();
    pause_for(LONG_WAIT);
    pause_for(LONG_WAIT);
}

/* The price of a hit goes to the score in hundreds. */
static void reward(uint8_t p, uint8_t full, uint8_t column)
{
    const uint8_t *frames = LATE(0x74E8);
    uint8_t i, n;

    for (i = 0; i != 9 && frames[i] != game.hit_frame; ++i)
        ;
    n = LATE(full ? 0x74FC : 0x74F2)[i];
    reward_show(n, column);
    game.add[p] = 2;
    for (++n; n; --n)
        lights();
    game.add[p] = 0;
}

/* Looks whether fighter p hits the other one. */
static void hit_look(uint8_t p)
{
    const uint8_t *row;
    uint8_t v = p ^ 1, i, f, gap, half, column;

    game.front = p;
    if (!game.step[p])
        return;
    f = SCRIPT(game.move[p], game.step[p]);
    row = ORIG(ATTACKS);
    for (i = 0; row[i] != f; )
        if (++i == 9)
            return;
    game.hit_frame = f;
    row = ORIG(ATTACK_ROWS) + 10 * (uint8_t)(8 - i);
    /* He must look at the other one. */
    if ((game.x[p] < game.x[v]) != (game.look[p] != 0))
        return;
    if (game.look[p] == game.look[v])
        row += ATTACK_SAME;
    for (i = 0; row[i] != game.frame[v]; )
        if (++i == 6)
            return;
    gap = game.x[0] < game.x[1] ? game.x[1] - game.x[0] : game.x[0] - game.x[1];
    gap &= 0xF8;
    if (gap != row[6] && gap != row[7])
        return;
    /* Two places in a row hit. The one that is no multiple of 16 is half a point. */
    half = gap & 8;
    column = game.x[v] >> 3;
    fall(v, row[8], row[9], half);
    f = game.points[p] + (half ? 1 : 2);
    if (f & 4)
        f |= 2;
    game.points[p] = f;
    lights();
    game.add[p] = 0;
    reward(p, !half, column);
    judge_show(half ? SAY_HALF : SAY_FULL);
    judge_show(SAY_POINT);
    pause_for(LONG_WAIT);
    judge_show(p ? SAY_WHITE : SAY_RED);
    bow();
}

void hits_look(void)
{
    hit_look(0);
    hit_look(1);
}
