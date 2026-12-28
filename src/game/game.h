#ifndef GAME_H
#define GAME_H

#include <stdint.h>

#include "mem/mem.h"
#include "spooge.h"

/* The pages of the game. docs/memory.md of SPO/OGE has the pages below 48. */
#define BANK_RULES   16         /* pages 32 and 33: src/rules */
#define BANK_VIEW    17         /* pages 34 and 35: src/view */
#define PAGE_PLAIN   24         /* work space while something loads, and for the banner of the flight */
#define PAGE_ORIG    48         /* 48 to 52: the original's memory from 0x61C6 on, as in gfx/pictures.json */
#define PAGE_ROOMS   54         /* 54 to 71: the rooms of the part, 6 pages each, one byte for each pixel */
#define PAGE_TILES   72         /* 72 to 75: the fighters' tiles, 128 bytes each */
#define PAGE_DATA    76         /* the cells, then the end of data/game.bin */
#define PAGE_TITLE   77         /* 77 to 82: the picture behind the title */
#define PAGE_SKY     83         /* 83 to 88: the picture behind the flight */

/* data/game.bin: tools/pack_game.py has its layout. */
#define ROOM_SIZE    49152UL
#define TILE_COUNT   214
#define TILE_SIZE    128
#define CELL_COUNT   38
#define CELL_SIZE    64
#define ROOM_COLOURS 195        /* indexes 32 to 226, 2 bytes each */
#define DATA_COLOURS (CELL_COUNT * CELL_SIZE)           /* offsets in PAGE_DATA */
#define DATA_COMMON  (DATA_COLOURS + 7 * 2 * ROOM_COLOURS)
#define DATA_FIGHTER (DATA_COMMON + 64)                 /* 48 colours of the sprites */
#define DATA_SHADOW  (DATA_FIGHTER + 96)
#define DATA_FRAMES  (DATA_SHADOW + 10)
#define FRAME_SIZE   38
#define FRAME_COUNT  47
#define DATA_SIZE    (DATA_FRAMES + FRAME_COUNT * FRAME_SIZE)
#define PLACE_TITLE  (5 * ROOM_SIZE)                    /* offsets in the file */
#define PLACE_TILES  (7 * ROOM_SIZE)
#define PLACE_DATA   (PLACE_TILES + (uint32_t)TILE_COUNT * TILE_SIZE)
#define GAME_SIZE    (PLACE_DATA + DATA_SIZE)

/* The cells, in the order of tools/art/small.py. */
#define CELL_BUBBLE  0
#define CELL_LAMP    5
#define CELL_FLYING  6          /* 4 pictures of 2 cells */
#define CELL_BOARD   14
#define CELL_CLOTH   16
#define CELL_BROKEN  17
#define CELL_PLANE   19         /* 6 across, 3 down */
#define CELL_WHEELS  37

/* A frame: PAGE_DATA has these. */
typedef struct {
    uint16_t first;             /* the number of its first tile */
    uint8_t tiles;
    uint8_t width, height;      /* of the original's picture, in bytes and lines */
    uint16_t ink;               /* its bytes that are not 0 */
    int8_t at[31];              /* x and y of each tile */
} frame_t;

/* The windows for data. MMU2 and MMU3 are free for whoever puts them back. The rules find
 * the first page of the original in MMU3. */
#define WINDOW2 0x4000
#define WINDOW3 0x6000
#define WINDOW_ORIG WINDOW3
#define ORIG_FIRST 0x61C6

#define ROM_FONT 0x3C00         /* the characters of the 48K ROM, 8 bytes each, from code 0 */

/* The pattern slots of the sprites, 4 bits for a pixel. */
#define SLOT_FIGHTERS 0         /* two halves of 32: 16 for each fighter */
#define SLOT_FLYING   64        /* 4 */
#define SLOT_MARK     68
#define SLOT_FLIGHT   72        /* 22 */

/* ---- Main memory: src/game/machine.c ---- */

#define FIFTIETH 1092           /* a frame of the 48K Spectrum in units of 64 T-states */
extern volatile uint8_t ticks;  /* frames that nothing has waited for */
extern int16_t frame_time;      /* a frame of the display, in the same units */
void frame_isr(void);
void orig_copy(void *to, uint16_t from, uint16_t len);     /* from the original's memory, over all its pages */

/* What page view gets and changes. */
extern uint8_t line[33];        /* a text */
extern uint8_t view_n, view_column;
extern uint8_t part;            /* 1 or 2 */

/* ---- Main memory: src/game/fighters.c ---- */

void fighters_first(void);
void fighters_hide(void);
void fighters_still(void);
void pass_wait(void);           /* until the next pass of the original starts */
void time_drop(void);           /* what went by does not count */
void frame_next(void);
void attributes_send(const uint8_t *from, uint8_t n);

/* ---- Main memory: src/game/sound.c ---- */

void sounds_first(void);
void voice_play(uint8_t say);
void click(void);

/* ---- Bank view: call with sp_far16(fn, SP_BANK16(BANK_VIEW)). They use MMU2 and MMU3, and
 * put them back. ---- */

void *load_first(void);         /* 0, or not 0 when the card fails */
void *load_part(void);
void *view_parts(void);         /* the question for the part. It sets `part` */
void *view_room(void);
void *view_panel(void);
void *view_clock(void);
void *view_judge(void);         /* the word view_n */
void *view_reward(void);
void *view_bonus(void);
void *view_won(void);
void *view_boards(void);
void *view_broken(void);
void *view_winner(void);
void *view_clean(void);         /* takes away what is on the room for a short time */
void *view_title(void);
void *view_menu(void);
void *view_travel(void);
extern uint8_t view_dirty;      /* not 0: view_clean has work */

#endif
