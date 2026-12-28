/* Runs the original's code in the test's own 48K Spectrum, and logs it.
 *
 * usage: original ROM PART.BIN KEYS POKES PASSES [speaker]
 *
 * plan.h describes KEYS and POKES. The ROM sees the key G only: it reads a key
 * to end the tune, and the letters of a name.
 * The log has a line for each event:
 *   D pass state...         the fighters are on the screen
 *   J n                     the judge shows word n
 *   N                       a note of the tune starts
 *   T names and scores      the title page is complete
 *   K                       the options wait for a key
 *   F room                  the flight to a room ends
 *   I                       the table waits for a letter
 *   W                       the last bout is won
 *   X n column              the price n of a hit
 *   R p                     fighter p wins the bout
 *   S n                     the boards break
 * Each has the time in T-states at its end.
 * Flags: n for no joystick, s for the speaker, f for a fast run with wrong times.
 *   O time v                a write to port 0xFE, with `speaker` only */
#include <stdio.h>
#include <string.h>
#include "z80.h"
#include "plan.h"

static int passes, speaker;
static int kempston = 1;
static uint8_t mark[65536];             /* the addresses where main looks */
static const uint16_t marks[] = { 0x6377, 0x7170, 0xA748, 0xD755, 0x6C16, 0xD498, 0x7243, 0x757D, 0x78CE, 0x6D8A, 0x72E7, 0xD6AB,
    0x74D5, 0xCA32, 0xA843, 0x7540, 0x721E, 0x7898 };

static uint8_t port_in(uint16_t port)
{
    int row, v = 0;

    if ((port & 255) == 0x1F)
        return kempston ? down(8) : 0xFF;
    if (port & 1)
        return 0xFF;
    for (row = 0; row != 8; ++row)
        if (!(port >> 8 & 1 << row))
            v |= pc < 0x4000 ? (row == 1) << 4 : down(row);
    return ~v;
}

static void port_out(uint16_t port, uint8_t v)
{
    if (!(port & 1) && speaker)
        printf("O %llu %d\n", (unsigned long long)now, v);
}

/* With SHOTS=FOLDER in the shell: the screen, 6912 bytes, at each event. */
static void shot(const char *name)
{
    static int n;
    char path[512];
    FILE *f;

    if (!getenv("SHOTS"))
        return;
    snprintf(path, sizeof path, "%s/%04d-%s-%d.scr", getenv("SHOTS"), n++, name, pass);
    f = fopen(path, "wb");
    fwrite(mem + 0x4000, 1, 6912, f);
    fclose(f);
}

int main(int argc, char **argv)
{
    FILE *f = fopen(argv[1], "rb");
    int shift = 0;                      /* part 2 has its code 6 bytes later from 0x6F2A on */
    int v;
    uint64_t frame = FRAME_T, last = 0;     /* the last event that is not a note */

    fread(mem, 1, 16384, f);
    fclose(f);
    f = fopen(argv[2], "rb");
    fread(mem + 0x61C6, 1, 40000, f);
    fclose(f);
    plan_open(argv[3], argv[4]);
    passes = atoi(argv[5]);
    speaker = argc > 6 && strchr(argv[6], 's');
    if (argc > 6 && strchr(argv[6], 'n'))
        kempston = 0;
    if (mem[0x70FB] != 0xC5)
        shift = 6;
    pc = 0x6BC0;
    sp = 0xFF40;
    iy = 0x5C3A;
    reg_i = 0x3F;
    fast = argc > 6 && strchr(argv[6], 'f') != 0;
    for (v = 0; v != sizeof marks / sizeof *marks; ++v)
        mark[marks[v] + (marks[v] > 0x6F2A && marks[v] < 0x7903 ? shift : 0)] = 1;
    for (;;) {
        if (now > frame) {
            frame += FRAME_T;
            if (iff1) { iff1 = 0; push(pc); pc = 0x38; now += 7; halted = 0; }
        }
        if (now > last + 3500000ull * 90)
            return 0;                   /* the title waits, and no key comes */
        if (fast && mem[pc] == 0x1B && (mem[pc + 1] & 0xFE) == 0x7A && (mem[pc + 2] & 0xFE) == 0xB2 && mem[pc + 3] == 0x20 && mem[pc + 4] == 0xFB)
            pair_set(D, 1);             /* a wait */
        if (!mark[pc]) {
            step();
            continue;
        }
        if (fast && (pc == 0xA748 || pc == 0xCA32 || pc == 0xA843)) {
            now += 400000;
            pc = pop();                 /* a note, a voice, a noise */
            continue;
        }
        if (pc == 0x6377) {
            const plan_t *k;
            ++pass;
            last = now;
            shot("D");
            printf("D %d x=%02x%02x%02x%02x look=%02x%02x ask=%02x%02x move=%02x%02x step=%02x%02x frame=%02x%02x shown=%02x points=%02x%02x digits=",
                pass, mem[0x61C8], mem[0x61C9], mem[0x61CA], mem[0x61CB], mem[0x61D4], mem[0x61D5], mem[0x61D8], mem[0x61D9],
                mem[0x61DA], mem[0x61DB], mem[0x61DC], mem[0x61DD], mem[0x61DE], mem[0x61DF], mem[0x61E0], mem[0x684D], mem[0x684E]);
            for (v = 0; v != 10; ++v)
                printf("%x", mem[0x68A0 + v]);
            printf(" clock=%02x%02x%02x rounds=%02x%02x room=%02x%02x time=%llu", mem[0x6FAA + shift], mem[0x6FAB + shift], mem[0x6FAC + shift],
                mem[0x6FE3 + shift], mem[0x6FE4 + shift], mem[0x6F20], mem[0x6F21], (unsigned long long)now);
            printf("\n");
            if (pass >= passes)
                return 0;
            for (k = plan_pokes; k->from >= 0; ++k)
                if (k->from == pass)
                    mem[k->to] = (uint8_t)k->row;
        } else if (pc == 0x7170 + shift)
            shot("J"), printf("J %d time=%llu\n", mem[0x7083 + shift], (unsigned long long)now);
        else if (pc == 0xA748)
            printf("N time=%llu\n", (unsigned long long)now);
        else if (pc == 0xD755)
            { int n; printf("T "); for (n = 0; n != 5; ++n) printf("%.3s%.5s", mem + 0xD594 + 14 * n, mem + 0xD599 + 14 * n); printf(" time=%llu\n", (unsigned long long)now); }
        else if (pc == 0x6C16)
            { ++waits; shot("K"); printf("K time=%llu\n", (unsigned long long)now); if (waits > 20) return 0; }
        else if (pc == 0xD498)
            shot("F"), printf("F %d time=%llu\n", mem[0x6F20], (unsigned long long)now);
        else if (pc == 0x7540 + shift)
            printf("X %d %d time=%llu\n", r8[C], mem[0x6B8F], (unsigned long long)now);
        else if (pc == 0x721E + shift)
            printf("R %d time=%llu\n", r8[C], (unsigned long long)now);
        else if (pc == 0x7898 + shift)
            printf("S %d time=%llu\n", r8[A], (unsigned long long)now);
        else if (pc == 0x7243 + shift || pc == 0x757D + shift || pc == 0x78CE + shift || pc == 0x6D8A)
            shot(pc == 0x7243 + shift ? "R" : pc == 0x757D + shift ? "X" : pc == 0x6D8A ? "B" : "S");
        else if (pc == 0x72E7 + shift)
            shot("A");
        else if (pc == 0xD6AB)
            shot("I"), printf("I time=%llu\n", (unsigned long long)now);
        else if (pc == 0x74D5 + shift)
            shot("W"), printf("W time=%llu\n", (unsigned long long)now);
        step();
    }
}
