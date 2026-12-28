#ifndef RULES_H
#define RULES_H

#include <stdint.h>

/* The rules of the game. They change `game` and never the screen. docs/map.md has where
 * each number comes from. Fighter 0 is red and starts at the left, fighter 1 is white. */

#define RIGHT 0xFF              /* the way that a fighter looks. 0: left */

#define MODE_ONE  0             /* one player, against the computer */
#define MODE_TWO  1
#define MODE_DEMO 2             /* the computer against itself */

/* Moves that the rules know by number. The others are rows of the scripts only. */
#define MOVE_NONE      0x00
#define MOVE_JUMP      0x01
#define MOVE_RIGHT     0x03
#define MOVE_LEFT      0x07
#define MOVE_FLY       0x09     /* the flying kick */
#define MOVE_OVER_R    0x0A     /* a somersault to the right */
#define MOVE_TURN_LOW     0x0D
#define MOVE_SPIN      0x0F
#define MOVE_OVER_L    0x10
#define MOVE_BOW       0x12

/* What the judge says. */
#define SAY_BEGIN 0
#define SAY_WHITE 1
#define SAY_RED   2
#define SAY_STOP  3
#define SAY_HALF  4
#define SAY_FULL  5
#define SAY_POINT 6
#define SAY_JUDGE 8

#define FLY_COUNT 7             /* the things that fly in the first extra scene */

typedef struct {
    uint8_t x[2], y[2];         /* the place. y counts up from the bottom, 0x27 on the ground */
    uint8_t look[2];            /* RIGHT or 0 */
    uint8_t front;              /* the one who attacks: he is in front */
    uint8_t ask[2];             /* the move that the player or the computer wants */
    uint8_t move[2], step[2];   /* the script that runs, and how many of its pictures were shown */
    uint8_t frame[2];
    uint8_t shown;              /* bit 0: fighter 0 is in the picture. bit 1: fighter 1 */
    uint8_t mode;
    uint8_t points[2];          /* bits 0 to 2: half points. 3 to 5: rounds. 6 and 7: bouts won */
    uint8_t digits[10];         /* two scores of 5 digits */
    uint8_t add[2];             /* what lights() adds to a score */
    uint8_t tick, ones, tens;   /* the clock. The digits are characters */
    uint8_t rounds, blocks;     /* rounds that are left, and blocks of three */
    uint8_t keys, stick;        /* the last direction from the keys of player 1, and of player 2 */
    uint8_t held[2];            /* the keys down and button, in the last pass */
    uint8_t room, laps;
    uint8_t fly_count, fly_left; /* the first extra scene */
    uint8_t extra;              /* 0 or 1: which extra scene is next */
    uint8_t hit_frame;
    uint16_t seed;              /* a place in the ROM */
} game_t;

extern game_t game;

/* The table of the best scores: 5 rows of a sign, 3 letters and 5 digits as characters. */
#define BEST_ROWS 5
typedef struct {
    uint8_t name[3], score[5];
} best_t;
extern best_t best[BEST_ROWS];
extern uint8_t best_new;        /* the row that gets a name now, or 0xFF */

/* The part of the game: how many rooms it has, and how much later its code and tables
 * are than those of part 1, from 0x6F2A on. */
extern uint8_t part_rooms, part_shift;

/* A byte of the original's memory, below 0x81C6 only: that is the page which is there. The
 * tables from 0x6F2A on are LATE. orig_copy reaches everything. */
#ifdef HOST
extern const uint8_t *orig_mem;
#define ORIG(a) (orig_mem + (a))
#define ROM(a)  (orig_mem[a])
#else
#include "game/game.h"
#define ORIG(a) ((const uint8_t *)(WINDOW_ORIG + ((a) - ORIG_FIRST)))
#define ROM(a)  (*(const uint8_t *)(a))
#endif
#define LATE(a) ORIG((a) + part_shift)

/* The game. It never returns. */
void *rules_run(void);

/* ---- What the rules need from outside ---- */

/* A time of the original, in units of 64 T-states of its 3.5 MHz. */
#define TIME(t) ((uint16_t)((t) / 64))
#define LONG_WAIT TIME(1938000UL)       /* its empty loop of 65536, in memory that the display slows down */
#define LIGHTS_TIME TIME(24000UL)       /* what the original needs to show the lights */

void orig_copy(void *to, uint16_t from, uint16_t len);
void picture(void);             /* the fighters, for as long as the original's pass takes */
void pause_for(uint16_t time);
uint8_t keys_row(uint8_t row);  /* the keys that are down, bit 0 the outer one. row is 0 for 0xFEFE to 7 */
uint8_t keys_stick(void);       /* right 1, left 2, down 4, up 8, button 16. 0xFF: no joystick */
void room_show(void);           /* the room game.room, with the panel */
void panel_show(void);          /* the lights and both scores */
void clock_show(void);
void judge_show(uint8_t say);   /* the word and the voice */
void reward_show(uint8_t n, uint8_t column); /* the price of a hit */
void bonus_show(void);          /* the time that is left, as points */
void won_show(uint8_t who);
void flying_show(uint8_t n, uint8_t column); /* the thing n of the first extra scene */
uint8_t fighter_ink(uint8_t column, uint8_t row);   /* the pixels of fighter 1 on the top line of a
                                 * character, where the last picture has him */
void boards_show(void);
void boards_broken(uint8_t n);
void winner_show(void);
void travel_show(uint8_t who);
void title_show(void);
void title_menu(void);
uint8_t letter_get(void);       /* the next key for a name */
void tune_play(uint8_t notes);  /* 0: until a key is down */
void hit_noise(void);

#endif
