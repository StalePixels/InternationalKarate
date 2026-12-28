/* What the players and the computer want to do. */
#include "inside.h"

uint8_t stick_there;            /* a Kempston joystick answers */

#define HELD_DOWN 2             /* the keys down and button, together: a low punch */
#define HELD_FIRE 4

/* A direction is 1 for up and goes on with the clock to 8. The button adds 8. */
static uint8_t direction(uint8_t up, uint8_t up_right, uint8_t up_left, uint8_t left, uint8_t right,
                         uint8_t down_right, uint8_t down, uint8_t down_left)
{
    uint8_t d = 0;

    if (up) d = 1;
    if (up_right) d = 2;
    if (up_left) d = 8;
    if (left) d = 7;
    if (right) d = 3;
    if (down_right) d = 4;
    if (down) d = 5;
    if (down_left) d = 6;
    return d;
}

/* The button of a set of keys. With both keys new, player 2 has a low punch with no turn before it. */
static uint8_t button(uint8_t p, uint8_t d, uint8_t down, uint8_t fire, uint8_t both)
{
    uint8_t was = game.held[p], is = (down ? HELD_DOWN : 0) | (fire ? HELD_FIRE : 0);

    game.held[p] = is;
    if (d && fire)
        d += 8;
    if (is == (HELD_DOWN | HELD_FIRE))
        d = both;
    if (was + is == 2 * HELD_FIRE + HELD_DOWN)
        d = MOVE_TURN_LOW;
    return d;
}

static uint8_t stick_read(void)
{
    const uint8_t *from = LATE(0x7589);
    uint8_t v = keys_stick() & 0x1F, i;

    if (!v) {
        game.held[1] = 0;
        return 0;
    }
    if (!(v & 15))
        return 0;
    for (i = 0; i != 9 && from[i] != (v & 15); ++i)
        ;
    i = LATE(0x7593)[i];
    return v & 16 ? i + 8 : i;
}

void input_read(void)
{
    uint8_t a, b, c, d;

    game.stick = stick_there ? stick_read() : 0;
    a = keys_row(2);                    /* Q W E */
    b = keys_row(1);                    /* A S D */
    c = keys_row(0);                    /* Z X C */
    d = direction(a & 2, a & 4, a & 1, b & 1, b & 4, c & 8, c & 4, c & 2);
    d = button(0, d, c & 4, b & 2, MOVE_TURN_LOW);
    if (game.mode == MODE_ONE && game.stick)
        d = game.stick;
    game.keys = d;
    game.ask[0] = d;
    if (game.stick) {
        /* With one player, the computer finds its last wish here, and can keep it. */
        if (game.mode == MODE_TWO)
            game.ask[1] = game.stick;
        return;
    }
    if (game.mode == MODE_TWO) {
        a = keys_row(5);                /* P O I */
        b = keys_row(6);                /* L K J */
        c = keys_row(7);                /* SYMBOL SHIFT M N */
        d = direction(a & 2, a & 1, a & 4, b & 8, b & 2, c & 2, c & 4, c & 8);
        game.stick = button(1, d, c & 4, b & 4, 0x11);
    }
    game.ask[1] = game.stick;
}

/* The moves are for a fighter who looks right. */
void input_turn(uint8_t p)
{
    const uint8_t *from = LATE(0x75E7);
    uint8_t i;

    for (i = 0; i != 10; ++i)
        if (from[i] == game.ask[p]) {
            game.ask[p] = from[10 + i];
            return;
        }
}

/* ---- The computer ---- */

static uint8_t rnd(void)
{
    game.seed = (game.seed + 1) & 0x1FFF;
    return ROM(game.seed) & 7;
}

static void think(uint8_t p)
{
    const uint8_t *plan, *calm = ORIG(0x67B8);
    uint8_t v = p ^ 1, gap, right = game.x[p] < game.x[v], i;

    gap = right ? game.x[v] - game.x[p] : game.x[p] - game.x[v];
    if (right == (game.look[p] != 0)) {
        if (gap >= 0x38) {
            game.ask[p] = right ? MOVE_RIGHT : MOVE_LEFT;
            return;
        }
        plan = ORIG(right ? 0x6788 : 0x67A0);
        if (gap >= 0x20)
            plan += 8;
    } else {
        if (gap >= 0x20) {
            game.look[p] = ~game.look[p];
            return;
        }
        plan = ORIG(right ? 0x6798 : 0x67B0);
    }
    /* While the other one does something, it is calm half of the time. */
    for (i = 0; i != 10 && calm[i] != game.move[v]; ++i)
        ;
    if (i == 10 && rnd() & 2)
        plan = calm;
    game.ask[p] = plan[rnd()];
}

void computer(void)
{
    if (game.mode == MODE_TWO)
        return;
    if (game.mode == MODE_DEMO)
        think(0);
    think(1);
}
