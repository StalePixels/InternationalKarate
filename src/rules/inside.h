#ifndef INSIDE_H
#define INSIDE_H

/* Between the files of the rules. */
#include "rules/rules.h"

#define SCRIPT(m, i) (*ORIG(0x6419 + (uint16_t)(m) * 16 + (i)))

/* fight.c */
void pass_draw(void);
void sides_keep(void);
void kick_go(uint8_t p);
void walk_go(void);
void hits_look(void);
void turns_look(void);
void bow(void);
void lights(void);

/* input.c */
void input_read(void);
void input_turn(uint8_t p);
void computer(void);
extern uint8_t stick_there;

/* extra.c */
void extra_run(uint8_t who);

/* game.c */
#define OVER_NO    0
#define OVER_TITLE 1            /* back to the title, with no name for the table */
#define OVER_SCORE 2            /* back to the title. The best score can get a name */

#endif
