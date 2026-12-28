/* The sounds. The tune is on the AY chip, with the original's notes. The voices, the hits
 * and the noise are on the speaker, at the original's times. The game stands still for all
 * of them, as the original does. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <z80.h>

#include "game/game.h"
#include "rules/rules.h"

/* The original's places. */
#define NOTES    0xA7D5         /* the length of half a wave for each note, in steps of 96 T-states */
#define TUNE_A   0xA8D0         /* the tune, one byte before its first note */
#define TUNE_B   0xA9B2
#define TUNE_END 0x40           /* the voice starts again, at an address that the state has */
#define TUNE_BACK_A 0xA71E
#define TUNE_BACK_B 0xA722
#define NOISE    0x03E8         /* noise is the lowest bit of the ROM from here on */

/* How long the original's notes are, in units of 64 T-states. */
#define T_TONE   6922           /* two voices */
#define T_NOISE  6288           /* one long noise */
#define T_BEAT   1497           /* a quarter of a drum with a pattern */

/* AY registers. */
#define AY_NOISE  6
#define AY_MIXER  7
#define AY_VOLUME 8

static uint16_t tune_a, tune_b;
static int16_t late;            /* the time since the last frame started */

static void slow(void) { ZXN_NEXTREG(REG_TURBO_MODE, 0x00); }
static void quick(void) { ZXN_NEXTREG(REG_TURBO_MODE, 0x03); }

/* n times 64 T-states, more than 0, at 3.5 MHz.
 *     while (n--) wait(64); */
static void delay(uint16_t n) __naked __z88dk_fastcall __preserves_regs(c,d,e,iyl,iyh)
{
    (void)n;
__asm
delay_next:
    ld b,2                      ; 7
delay_more:
    djnz delay_more             ; 21
    jp delay_on                 ; 10
delay_on:
    dec hl                      ; 6
    ld a,h                      ; 4
    or l                        ; 4
    jr nz,delay_next            ; 12
    ret
__endasm;
}

/* Voices: one bit for each time of 425 T-states, the highest first.
 *     do
 *         for (v = *from++, n = 8; n; --n, v <<= 1) { speaker(v & 0x80); wait(425); }
 *     while (--bytes); */
static void bits_play(const uint8_t *from, uint16_t bytes) __naked __z88dk_callee __preserves_regs(iyl,iyh)
{
    (void)from;
    (void)bytes;
__asm
    pop bc
    pop hl
    pop de
    push bc
bits_byte:
    ld c,(hl)
    inc hl
    ld b,8
bits_bit:
    ld a,c
    rrca
    rrca
    rrca
    and 0x10
    out (0xFE),a
    rlc c
    ld a,23
bits_wait:
    dec a
    jr nz,bits_wait
    djnz bits_bit
    nop
    nop
    nop
    nop
    nop
    nop
    dec de
    ld a,d
    or e
    jr nz,bits_byte
    xor a
    out (0xFE),a
    ret
__endasm;
}

/* Noise: 256 * n steps of some 92 T-states. The pattern turns, and a step with a bit in it
 * gives the speaker the next bit of the ROM.
 *     for (from = NOISE, n *= 256; n; --n) {
 *         pattern = rotate_right(pattern);
 *         if (pattern & 0x80) speaker(*++from & 1);
 *         wait(92);
 *     } */
static void noise_play(uint8_t n, uint8_t pattern) __naked __z88dk_callee __preserves_regs(iyl,iyh)
{
    (void)n;
    (void)pattern;
__asm
    pop hl
    pop bc                      ; c = n, b = pattern
    push hl
    ld d,b
    ld b,0
    ld hl,NOISE
noise_step:
    rrc d                       ; 8
    jr nc,noise_skip            ; 7, or 12
    inc hl                      ; 6
    ld a,(hl)                   ; 7
    and 1                       ; 7
    rlca                        ; 4
    rlca                        ; 4
    rlca                        ; 4
    rlca                        ; 4
    out (0xFE),a                ; 11
    nop
    nop
    jp noise_on                 ; 10
noise_skip:
    ld a,3                      ; 7
noise_wait:
    dec a
    jr nz,noise_wait            ; 43
    jp noise_on                 ; 10
noise_on:
    djnz noise_step             ; 13
    dec c
    jr nz,noise_step
    xor a
    out (0xFE),a
    ret
__endasm;
}

static void ay(uint8_t reg, uint8_t v)
{
    z80_outp(__IO_AY_REG, reg);
    z80_outp(__IO_AY_DAT, v);
}

static void ay_quiet(void)
{
    ay(AY_VOLUME, 0);
    ay(AY_VOLUME + 1, 0);
    ay(AY_VOLUME + 2, 0);
}

void sounds_first(void)
{
    ay_quiet();
    ay(AY_MIXER, 0x1C);         /* tones on A and B, noise on C */
    tune_a = TUNE_A;
    tune_b = TUNE_B;
}

/* ---- The speaker ---- */

/* Where each word is, and how many bytes it has. */
static const uint16_t words[7][2] = {
    { 0xCA6B, 0x180 }, { 0xCFAB, 0x160 }, { 0xCE5B, 0x150 }, { 0xD26B, 0x180 }, { 0xCBEB, 0x140 }, { 0xD10B, 0x160 }, { 0xCD2B, 0x130 }
};

void voice_play(uint8_t say)
{
    uint8_t old = ZXN_READ_MMU3();

    if (say > 6)
        return;                 /* the original has no voice for the last word */
    fighters_still();
    /* all words are in one page */
    ZXN_WRITE_MMU3(PAGE_ORIG + (uint8_t)((0xCA6B - ORIG_FIRST) >> 13));
    intrinsic_di();
    slow();
    bits_play(SP_PTR(WINDOW3 + ((words[say][0] - ORIG_FIRST) & 0x1FFF)), words[say][1]);
    quick();
    intrinsic_ei();
    ZXN_WRITE_MMU3(old);
    time_drop();
}

void hit_noise(void)
{
    fighters_still();
    intrinsic_di();
    slow();
    noise_play(11, 0x5B);
    quick();
    intrinsic_ei();
    time_drop();
}

void click(void)
{
    z80_outp(0xFE, 0x10);
    z80_outp(0xFE, 0);
}

/* ---- The tune ---- */

static uint8_t orig_byte(uint16_t a)
{
    static uint8_t v;

    orig_copy(&v, a, 1);
    return v;
}

/* The next note of a voice. */
static uint8_t note_next(uint16_t *at, uint16_t back)
{
    static uint16_t to;
    uint8_t v;

    ++*at;
    v = orig_byte(*at);
    if (v == TUNE_END) {
        orig_copy(&to, back, 2);
        *at = to;
        v = orig_byte(to);
    }
    return v;
}

/* Waits for a time that starts where the last one ended, also inside a frame. */
static void note_wait(uint16_t n)
{
    late += n;
    if (late >= frame_time) {
        do {
            frame_next();
            late -= frame_time;
        } while (late >= frame_time);
        n = late;
    }
    if (n) {
        slow();
        delay(n);
        quick();
    }
}

static void tone(uint8_t channel, uint8_t half, uint8_t volume)
{
    /* The original's wave has 2 * 96 * half T-states of 3.5 MHz, the AY's 16 * n of 1.75 MHz */
    uint16_t n = half * 97U / 16;

    channel <<= 1;
    ay(channel, (uint8_t)n);
    ay(channel + 1, n >> 8);
    ay(AY_VOLUME + (channel >> 1), half == 1 ? 0 : volume);
}

/* The noise of the original has more or fewer changes, by the bits of the other voice. */
static uint8_t noise_period(uint8_t pattern)
{
    uint8_t n = 0;

    for (; pattern; pattern >>= 1)
        n += pattern & 1;
    return n ? 24 / n : 31;
}

static void note(void)
{
    uint8_t a = note_next(&tune_a, TUNE_BACK_A) + 12, pattern = note_next(&tune_b, TUNE_BACK_B), b = pattern + 12, n;
    uint16_t half;

    if (!(a & 0x80)) {
        tone(0, orig_byte(NOTES + a), 13);
        tone(1, orig_byte(NOTES + b), 12);
        note_wait(T_TONE);
        return;
    }
    /* A drum: the other voice is quiet. */
    ay_quiet();
    if (a == 0xC0) {
        /* 19 waves, each longer than the last by the same time */
        for (n = 0, half = 8; n != 19; ++n, half += 65) {
            ay(0, (uint8_t)half);
            ay(1, half >> 8);
            ay(AY_VOLUME, 13);
            note_wait(half * 11 / 16);
        }
        return;
    }
    ay(AY_NOISE, noise_period(pattern));
    if (a == 0xFF) {
        ay(AY_VOLUME + 2, 12);
        note_wait(T_NOISE);
        return;
    }
    for (n = 8; n; n >>= 1) {
        ay(AY_VOLUME + 2, a & n ? 12 : 0);
        note_wait(T_BEAT);
    }
}

static uint8_t any_key(void)
{
    uint8_t row, v = 0;

    for (row = 0; row != 8; ++row)
        v |= keys_row(row);
    return v;
}

/* A bout's end starts the second voice again but not the first, as in the original. */
void tune_play(uint8_t notes)
{
    uint8_t n = notes;

    if (!notes)
        tune_a = TUNE_A;
    tune_b = TUNE_B;
    late = 0;
    ticks = 0;
    do {
        note();
        if (notes ? !--n : any_key())
            break;
    } while (1);
    ay_quiet();
    ay(AY_NOISE, 0);
    time_drop();
}
