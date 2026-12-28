/* The state of the game, in main memory: the drawing and the tests read it. */
#include "rules/rules.h"

game_t game;
best_t best[BEST_ROWS];
uint8_t best_new = 0xFF;
uint8_t part_rooms, part_shift;
