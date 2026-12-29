/* z80cmp.c - random instructions on one of our two Z80s, the state after each: tests/test_unix.py compares them
 * cc z80cmp.c: unix/z80.h's; -DOLD: z80run.c's. Documented instructions; the flags without bits 3 and 5. */
#ifdef OLD
#include <setjmp.h>
#include <stdlib.h>
static jmp_buf gone;
#define exit(n) longjmp(gone, 1)     /* it stops at what it does not know: "skipped" */
#define main z80run_main
#include "z80run.c"
#undef main
#define MEM M
#else
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16;
static u8 MEM[65536]; static unsigned long long cyc;
static u8 rd(u16 a) { return MEM[a]; } static void wr(u16 a, u8 v) { MEM[a] = v; }
static u8 in(u16 a) { return a; } static void out(u16 a, u8 v) { (void)a; (void)v; }
#include "../unix/z80.h"
#endif
static unsigned seed = 1; static u8 rnd(void) { seed = seed * 1103515245u + 12345; return seed >> 16; }
int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 1000; unsigned sum = 0;
#ifndef OLD
    z80init();
#endif
    for (long k = 0; k < n; k++) {
        static const u8 no[] = { 0x76, 0xCB, 0xDD, 0xED, 0xFD, 0xF3, 0xFB, 0xD3, 0xDB };
        static const u8 edok[] = { 0x42, 0x43, 0x44, 0x4A, 0x4B, 0x52, 0x53, 0x5A, 0x5B, 0x62, 0x67, 0x6A, 0x6F, 0x72, 0x73, 0x7A, 0x7B, 0xA0, 0xA1, 0xA8, 0xA9, 0xB0, 0xB1, 0xB8, 0xB9 };
        static const u8 ixok[] = { 0x09, 0x19, 0x21, 0x22, 0x23, 0x29, 0x2A, 0x2B, 0x34, 0x35, 0x36, 0x39, 0x46, 0x4E, 0x56, 0x5E, 0x66, 0x6E, 0x70, 0x71, 0x72, 0x73, 0x74, 0x75, 0x77, 0x7E, 0x86, 0x8E, 0x96, 0x9E, 0xA6, 0xAE, 0xB6, 0xBE, 0xE1, 0xE3, 0xE5, 0xE9 };
        u8 c[4], b[12]; int kind = rnd() & 7; unsigned h = 0; u16 ix, iy, sp = 0x9000 + rnd() * 2; u8 f, a;
        for (int i = 0; i < 4; i++) c[i] = rnd();
        if (kind == 0) { c[0] = 0xCB; if ((c[1] & 0xF8) == 0x30) c[1] ^= 0x40; }
        else if (kind == 1) { c[0] = 0xED; c[1] = edok[c[1] % sizeof edok]; }
        else if (kind < 4) { c[0] = kind == 2 ? 0xDD : 0xFD; if (rnd() & 1) { c[1] = 0xCB; c[3] = (c[3] & 0xF8) | 6; if ((c[3] & 0xF8) == 0x30) c[3] ^= 0x40; } else c[1] = ixok[c[1] % sizeof ixok]; }
        else while (memchr(no, c[0], sizeof no)) c[0] = rnd();
        { static u8 fresh[65536]; if (!k) for (int i = 0; i < 65536; i++) fresh[i] = i * 31 + (i >> 8); memcpy(MEM, fresh, 65536); } memcpy(MEM + 0x4000, c, 4);
        for (int i = 0; i < 12; i++) b[i] = rnd();
        if (kind == 1 && c[1] >= 0xB0) { b[0] = 0; b[2] = 0x50; b[4] = 0x58; }      /* LDIR and its like: short, far from this code */
        f = b[10] & 0xD7; a = b[11]; ix = 0x6000 + b[6] * 8; iy = 0x7000 + b[7] * 8;
#ifdef OLD
        for (int i = 0; i < 6; i++) r[i] = b[i]; r[7] = a; F = f; IX = ix; IY = iy;
#else
        for (int i = 0; i < 6; i++) R[i] = b[i]; A_ = a; FL = f; XY[0] = ix; XY[1] = iy; memset(R2, 0, 8);
#endif
        SP = sp; PC = 0x4000; cyc = 0;
#ifdef OLD
        memset(alt, 0, sizeof alt);
#endif
#ifdef OLD
        if (setjmp(gone)) { puts("skipped"); continue; }
#endif
        do step(); while (kind == 1 && PC == 0x4000);        /* (z80run.c does LDIR in one step) */
        for (int i = 0; i < 65536; i++) h = h * 33 + MEM[i];
#ifdef OLD
        printf("%02X%02X%02X%02X PC%04X SP%04X A%02X F%02X %02X%02X%02X%02X%02X%02X %04X %04X %08X\n", c[0], c[1], c[2], c[3], PC, SP, r[7], F & 0xD7, r[0], r[1], r[2], r[3], r[4], r[5], IX, IY, h);
#else
        printf("%02X%02X%02X%02X PC%04X SP%04X A%02X F%02X %02X%02X%02X%02X%02X%02X %04X %04X %08X\n", c[0], c[1], c[2], c[3], PC, SP, A_, FL & 0xD7, R[0], R[1], R[2], R[3], R[4], R[5], XY[0], XY[1], h);
#endif
    }
    return 0;
}
