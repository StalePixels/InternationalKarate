#ifndef VIEW_INSIDE_H
#define VIEW_INSIDE_H

/* Between the files of bank view. */
#include <stdint.h>
#include "game/game.h"

/* Of the common colours: tools/art/common.py. */
#define C_BLACK    0
#define C_SHADOW   1
#define C_TEXT     2            /* and the 7 after it, one for each row of a letter */
#define C_GREEN    10           /* the same */
#define C_PANEL    18
#define C_EDGE     20
#define C_BUBBLE   21
#define C_OFF      23           /* two colours for each lamp */
#define C_RED_ON   25
#define C_WHITE_ON 27
#define C_RED_LIGHT 26
#define C_WOOD     8
#define C_WOOD_DARK 24

/* The styles of a text: the first of its 8 colours, or one colour with STYLE_FLAT. */
#define STYLE_FLAT 0x80

void windows_open(void);
void windows_close(void);
void back_set(uint8_t page);    /* the picture that is behind everything, 6 pages */
void back_show(uint8_t colours); /* on the screen, with the colours of this number in PAGE_DATA */
void area_clean(uint8_t column, uint8_t row, uint8_t w, uint8_t h);
void area_fill(uint8_t column, uint8_t row, uint8_t w, uint8_t h, uint8_t colour);
void area_later(uint8_t column, uint8_t row, uint8_t w, uint8_t h);     /* view_clean cleans it */
void text_put(uint8_t column, uint8_t row, uint8_t n, uint8_t style);   /* n characters of `line` */
void text_orig(uint16_t from, uint8_t column, uint8_t row, uint8_t n, uint8_t style);
void cell_put(uint8_t cell, uint8_t column, uint8_t row);
void cell_get(uint8_t cell, uint8_t *to);
void panel_new(void);           /* the panel is empty again */

#endif
