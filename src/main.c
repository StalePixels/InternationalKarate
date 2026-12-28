/* The start-up, then the game. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <z80.h>

#include "irq/irq.h"
#include "layer2/layer2.h"
#include "palette/palette.h"
#include "game/game.h"
#include "rules/rules.h"

/* Room for the table of 32 bytes, which starts at a multiple of 32. */
static uint8_t vectors[63];

/* The disk's BASIC program, for the question of the part. */
#define MENU_AT  100480UL
#define MENU_LEN 235
orig_read_t menu_read = { 0, MENU_AT, MENU_LEN, PAGE_PLAIN, 0 };

/* The card failed after the start-up: the red border says so. */
static void stop(void)
{
    ZXN_NEXTREG(REG_FALLBACK_COLOR, 0xE0);
    for (;;)
        ;
}

#define NEED(fn) do { if (sp_far16(fn, SP_BANK16(BANK_VIEW))) stop(); } while (0)

/* A frame of this display in units of 64 T-states of 3.5 MHz: the lines are 224 T-states
 * with the timing of a 48K Spectrum or a Pentagon, and 228 with the others. */
static int16_t frame_measure(void)
{
    uint8_t timing = ZXN_READ_REG(REG_MACHINE_TYPE) & 0x70, fast = sp_video_is_60hz();

    if (timing == RMT_TIMING_PENTAGON)
        return 1120;
    if (timing == RMT_TIMING_48)
        return fast ? 924 : FIFTIETH;
    return fast ? 940 : 1108;
}

int main(void)
{
    uint8_t old, n;

    intrinsic_di();
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);      /* 28 MHz */
    sp_far8(boot_run, SPO_PAGE_BOOT);
    z80_outp(0xFE, 0);
    ZXN_NEXTREG(REG_FALLBACK_COLOR, 0x00);
    NEED(load_first);
    if (sp_far8_ptr(orig_read, &menu_read, SPO_PAGE_DISK) != SPO_OK)
        stop();
    old = ZXN_READ_MMU3();
    ZXN_WRITE_MMU3(PAGE_DATA);
    sp_pal_9bit_load(RPC_SELECT_SPRITES_PALETTE_0, 0, SP_PTR(WINDOW3 + DATA_FIGHTER), 48);
    ZXN_WRITE_MMU3(old);
    fighters_first();
    sounds_first();
    frame_time = frame_measure();
    sp_irq_im2_on((void *)(((uint16_t)vectors + 31) & 0xFFE0), frame_isr);
    fighters_hide();
    /* The original has its picture on the screen for two seconds. */
    for (n = 100; n; --n)
        frame_next();
    NEED(view_parts);
    intrinsic_di();
    NEED(load_part);
    intrinsic_ei();
    ZXN_WRITE_MMU3(PAGE_ORIG);              /* the rules find it there */
    sp_far16(rules_run, SP_BANK16(BANK_RULES));
    for (;;)
        ;
}
