/* cpm128.c - our CP/M on Unix: it boots the real disk images (docs/UNIX.md)
 *
 *   cpm128 [options] IMAGE [IMAGE9]          use it in this terminal; F10, Ctrl-\ or REBOOT ends
 *   cpm128 [options] -s SCRIPT IMAGE [...]   do what the script says ("-": standard input), as fast as it goes
 *
 * The CCP, the BDOS, the BIOS and every program are the C128's own, on a simulated Z80, MMU, 80-column chip (VDC),
 * keyboard, 1351 mouse, timers and REU. Only what BIOS8502 does for the Z80 (src/boot/bios8502.s: the commands in
 * the mailbox at FD08) is done here, so no Commodore ROM is needed: a disk drive is an image file. Not a C128
 * emulator: there is no BASIC, no KERNAL, no 40-column screen, no sound, and disks take no time.
 */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef unsigned long long u64;

/* ------------------------------------------------------------------ memory and MMU */
static u8 ram[2][65536], z80rom[4096], sink[256];
static u8 *rp[256], *wp[256];           /* where each page is read and written now */
static u8 cr, pcr[4], rcr, ptr[4];      /* CR, PCRA-D, RCR, P0L P0H P1L P1H */
static int p0b, p0p, p1b = 0, p1p = 1;  /* pages 0 and 1: bank and page */
static int on8502;                      /* the 8502 looks: no Z80 ROM */
static u64 cyc;
static long badrom;
static u8 dbgmap[65536];                /* 1 stop at this address, 2 tell of writes */
static void die(const char *s);
static void map(void) {
    int b = cr >> 6 & 1, top = rcr & 8 ? "\4\20\40\100"[rcr & 3] : 0, bot = rcr & 4 ? "\4\20\40\100"[rcr & 3] : 0;
    for (int p = 0; p < 256; p++) {
        u8 *a = ram[b] + p * 256; int w = 1;
        if (p == 0) a = ram[p0b] + p0p * 256; else if (p == 1) a = ram[p1b] + p1p * 256;
        else if (p >= 256 - top || p < bot) a = ram[0] + p * 256;
        else if (!b && p < 16 && !on8502) { a = z80rom + (p << 8); w = 0; }   /* the Z80's ROM */
        rp[p] = a; wp[p] = w ? a : sink;
    }
    rp[255] = wp[255] = 0;
}
static u8 rd(u16 a) {
    u8 *p = rp[a >> 8];
    if (p) { if (p >= z80rom && p < z80rom + 4096) badrom++; return p[a & 255]; }
    if (a == 0xFF00) return cr;
    if (a < 0xFF05) return pcr[a - 0xFF01];
    return ram[0][a];                   /* FF: common in all our maps */
}
static void told(u16 a, u8 v);
static void wr(u16 a, u8 v) {
    u8 *p = wp[a >> 8];
    if (dbgmap[a] & 2) told(a, v);
    if (p) { if (p == sink) badrom++; p[a & 255] = v; return; }
    if (a == 0xFF00) { cr = v; map(); }
    else if (a < 0xFF05) { cr = pcr[a - 0xFF01]; map(); }
    else ram[0][a] = v;
}
static u8 in(u16 a); static void out(u16 a, u8 v);
#include "z80.h"

/* ------------------------------------------------------------------ time: the Z80 runs half the time at 4 MHz */
#define PHI (cyc >> 1)
static u32 SEC = 985248;                /* a second in the 1 MHz clock (PAL; -ntsc) */
static int HZ = 50;

/* ------------------------------------------------------------------ the VDC */
static u8 vr[256], vm[65536], vsel; static u64 vtouched; static long vwrites;
/* -answers: after each key and click, how long until something on the screen changes, and what the disks did before it */
static int answers, asked; static u64 askedat; static long askeddisk, ndisk; static char askedby[40]; static u32 SEC;
static void ask(const char *by, int n) {
    if (!answers) return;
    if (asked) printf("%-12s nothing\n", askedby);
    snprintf(askedby, sizeof askedby, n < 0 ? "%s" : n > 32 && n < 127 ? "%s %c" : "%s %02X", by, n); asked = 1; askedat = cyc; askeddisk = ndisk;
}
static void answered(u16 a, u8 v) {            /* (STILL: this many disk commands, two seconds' or more, and nothing new to see) */
    static long seen;
    if (!answers || vm[a] == v) return;
    if (ndisk - seen > 40) printf("%-12s STILL %ld\n", askedby, ndisk - seen); seen = ndisk;
    if (!asked) return;
    double t = (cyc - askedat) / 2. / SEC; asked = 0; printf("%-12s %.2f s%s", askedby, t, t > .25 ? "  SLOW" : "");
    if (ndisk > askeddisk) printf("  DISK %ld", ndisk - askeddisk); puts("");
}
static u16 vup(void) { return vr[18] << 8 | vr[19]; }
static void vset(u16 a) { vr[18] = a >> 8; vr[19] = a; }
static void vwrite(u8 v) {
    vr[vsel] = v; vwrites++;
    if (vsel == 31) { answered(vup(), v); vm[vup()] = v; vset(vup() + 1); vtouched = cyc; }
    if (vsel == 30) {
        int n = v ? v : 256; u16 a = vup(), b = vr[32] << 8 | vr[33];
        if (vr[24] & 128) { while (n--) { answered(a, vm[b]); vm[a++] = vm[b++]; } vr[32] = b >> 8; vr[33] = b; } else while (n--) { answered(a, vr[31]); vm[a++] = vr[31]; }
        vset(a); vtouched = cyc;
    }
}
static u8 vread(void) { u8 v; if (vsel != 31) return vr[vsel]; v = vm[vup()]; vset(vup() + 1); return v; }

/* ------------------------------------------------------------------ the CIAs: two timers and a clock each */
struct timer { u16 latch; u32 cnt; int run, one; };
static struct cia { struct timer t[2]; u8 icr, mask, cra, crb, tod[4], pra, prb, ddra, ddrb; int chain; u64 at; u64 todat; int todrun; } ci[2];
static u64 next = ~0ull;                /* when CIA1's timers want attention */
static void tick(void);
static long under(struct timer *t, u64 n) {
    long k; if (!t->run || !n) return 0;
    if (n <= t->cnt) { t->cnt -= n; return 0; }
    n -= t->cnt + 1; k = 1 + n / (t->latch + 1u); t->cnt = t->latch - n % (t->latch + 1u);
    if (t->one) { t->run = 0; t->cnt = t->latch; k = 1; }
    return k;
}
static void csync(int i) {
    struct cia *c = ci + i; u64 n = PHI - c->at; long a, b;
    c->at = PHI; a = under(c->t, n); b = under(c->t + 1, c->chain ? (u64)a : n);
    if (a) c->icr |= 1;
    if (b) { c->icr |= 2; if (!i) tick(); }
    if (!i) { next = ~0ull; for (int k = 0; k < 2; k++) if (c->t[k].run && !(k && c->chain)) { u64 w = (c->at + c->t[k].cnt + 1) * 2; if (w < next) next = w; } }
}
static int bcd(int v) { return v / 10 << 4 | v % 10; }
static int unbcd(int v) { return (v >> 4 & 7) * 10 + (v & 15); }
static u8 todrd(struct cia *c, int r) { /* tenths, seconds, minutes, hours */
    u64 t; int h;
    if (!c->todrun) return c->tod[r];
    t = (PHI - c->todat) * 10 / SEC; h = t / 36000 % 24;
    return r == 0 ? t % 10 : r == 1 ? bcd(t / 10 % 60) : r == 2 ? bcd(t / 600 % 60) : bcd(h % 12 ? h % 12 : 12) | (h > 11 ? 128 : 0);
}
static void todset(struct cia *c, int r, u8 v) {
    if (c->todrun) for (int i = 0; i < 4; i++) { u8 q = todrd(c, i); c->tod[i] = q; }
    if (r == 3 && (v & 0x1F) == 0x12) v ^= 128; /* the 6526 turns AM and PM round with a 12 */
    c->tod[r] = v;
    if (r == 0) c->todrun = 1;          /* it stands from the hours to the tenths; the others alone don't stop it */
    if (r == 3) c->todrun = 0;
    if (c->todrun) { int h = (c->tod[3] & 0x1F); h = unbcd(h) % 12 + (c->tod[3] & 128 ? 12 : 0);
        c->todat = PHI - (((h * 60ull + unbcd(c->tod[2])) * 60 + unbcd(c->tod[1])) * 10 + (c->tod[0] & 15)) * SEC / 10; }
}

/* ------------------------------------------------------------------ keyboard, mouse */
static u8 kdown[11], kpa = 255, kext = 255, pot[2]; static int buttons, holds;
static struct { u8 key, mods; } kq[65536]; static unsigned kqh, kqt; static int kheld;
static int mtx = -1, mty, mleft; static u64 ktouched;
static u8 krows(void) {
    u8 r = 255;
    for (int c = 0; c < 11; c++) if (!((c < 8 ? kpa : kext) >> (c & 7) & 1)) r &= ~kdown[c];
    if (buttons & 1) r &= ~16; if (buttons & 2) r &= ~1;
    return r;
}
/* places in the BIOS, found by the code that uses them: they move with every build. -1 in a byte: any */
static int find(const short *pat, int n, int at, int first, int *bank) {   /* `first`: the bank to look in first (bank 1 may have a cold boot's rest) */
    for (int j = 0, b = first; j < 2; j++, b = !b) for (int a = 0x200; a < 0xFF00; a++) {
        int i = 0; while (i < n && (pat[i] < 0 || ram[b][a + i] == pat[i])) i++;
        if (i == n) { *bank = b; return at < 0 ? a : ram[b][a + at] | ram[b][a + at + 1] << 8; }
    }
    return -1;
}
static int constpc = -1; static long polls;  /* where the BIOS's CONST is, how often a program asked it in vain */
static int kbb, khead = -1, ktail, mxb, mxa = -1, mya, ktb, ktab = -1;
static const short keytab[] = { 8, 0x7F, 13, 13, 4, 0x13 };                                                      /* KEYTAB's beginning */
static void learn(void) {
    static const short c[] = { 0x3A, -1, -1, 0x21, -1, -1, 0x96, 0xC8, 0x3E, 0xFF, 0xC9 };                     /* CONST */
    static const short x[] = { 0xED, 0x5B, -1, -1, 0x19, 0x11, 0x40, 0x01 }, y[] = { 0x3A, -1, -1, 0x5F, 0x16, 0, 0x19, 0x11, 200, 0 }; /* MTICK0 */
    constpc = find(c, 11, -1, 1, &kbb); khead = find(c, 11, 1, 1, &kbb); if (khead >= 0) ktail = find(c, 11, 4, 1, &kbb);
    if (khead >= 0xFC00 || (rcr & 2 && khead >= 0xE000)) kbb = 0;
    mxa = find(x, 8, 2, 0, &mxb); mya = find(y, 10, 1, 0, &mxb); ktab = find(keytab, 6, -1, 0, &ktb);
}
static int typed(void) { return kqh == kqt && !kheld; }
static void presskey(int key, int mods) { if (kqh - kqt < 65535) { kq[kqh & 65535].key = key; kq[kqh++ & 65535].mods = mods; } }
#define SHIFT 1
#undef CTRL
#define CTRL 2
#define CBM 4
#define ALT 8
static void presschar(int c) {
    static const u8 ct[] = { 0x2D, '{', 0x32, '}', 0x35, '~', 0x30, '`', 0x37, '\\', 0x39, 0x7F, 0 };
    for (int i = 0; i < 6; i++) if (ktab < 0 || ram[ktb][ktab + i] != keytab[i]) { learn(); break; }    /* (found while booting, it can be a copy in the disk cache, which GSX borrows) */
    if (c == 10) c = 13;
    if (ktab >= 0) for (int i = 0; i < 0x58; i++) for (int s = 0; s < 2; s++) if (ram[ktb][ktab + i * 2 + s] == c && c) { presskey(i, s); return; }
    for (int i = 0; ct[i]; i += 2) if (ct[i + 1] == c) { presskey(ct[i], CTRL); return; }
    if (c > 0 && c < 27) { for (int i = 0; i < 0x58; i++) if (ktab >= 0 && ram[ktb][ktab + i * 2] == c + 96) { presskey(i, CTRL); return; } }
}
/* a tick of the BIOS's timer: a key goes down or up, the mouse moves on (30 steps at most: more looks like the other way) */
static void tick(void) {
    static u8 h0, t0;                           /* the BIOS's buffer when the key went down: it is held until the scan has
                                                   seen it, but not long enough to repeat (some keys put nothing there) */
    if (kheld && ++kheld < 8 && khead >= 0 && ram[kbb][khead] == h0 && ram[kbb][ktail] == t0) return;
    memset(kdown, 0, sizeof kdown); if (holds & 1) kdown[1] |= 0x80; if (holds & 2) kdown[6] |= 0x10;
    if (kheld) { kheld = 0; ktouched = cyc; }
    else if (kqh != kqt && (khead < 0 || ram[kbb][khead] == ram[kbb][ktail])) {        /* the last one was read */
        int k = kq[kqt & 65535].key, m = kq[kqt & 65535].mods; kqt++; kheld = 1; ktouched = cyc; if (khead >= 0) { h0 = ram[kbb][khead]; t0 = ram[kbb][ktail]; }
        ask("key", ktab >= 0 ? ram[ktb][ktab + k * 2 + (m & SHIFT)] : k);
        kdown[k >> 3] |= 1 << (k & 7);
        if (m & SHIFT) kdown[1] |= 0x80; if (m & CTRL) kdown[7] |= 4; if (m & CBM) kdown[7] |= 0x20; if (m & ALT) kdown[10] |= 1;
    }
    if (mtx >= 0) {
        int x, y, dx, dy;
        if (mxa < 0) learn();
        if (mxa < 0 || !mleft) { mtx = -1; return; }
        mleft--; ktouched = cyc;
        x = ram[mxb][mxa] | ram[mxb][mxa + 1] << 8; y = ram[mxb][mya];
        dx = mtx - x; dy = mty - y;
        if (!dx && !dy) { mtx = -1; return; }
        if (vr[1] > 40) dy *= 2; else dx *= 2;
        if (dx > 28) dx = 28; if (dx < -28) dx = -28; if (dy > 28) dy = 28; if (dy < -28) dy = -28;
        pot[0] += dx * 2; pot[1] -= dy * 2;
    }
}

/* ------------------------------------------------------------------ the REU */
static u8 *reu, rr[16]; static u32 reusize = 512 << 10;
static const char *reufile;             /* -reufile: what is in it at the start, and with -w kept there at the end */
static void reukeep(void) { FILE *h = fopen(reufile, "wb"); if (!h || fwrite(reu, 1, reusize, h) != reusize || fclose(h)) perror(reufile); }
static void reugo(u8 c) {
    u32 a = rr[4] | rr[5] << 8, b = rr[6] | rr[7] << 8 | rr[8] << 16, n = rr[9] | rr[10] << 8;
    u8 keep[16], fix = rr[0xF]; memcpy(keep, rr, 16);
    rr[0] &= 0x1F; if (!(c & 128)) return;
    if (!n) n = 65536;
    while (n) {
        u8 *m = ram[0] + (a & 0xFFFF), *q = reu + b % reusize, t;
        n--;
        switch (c & 3) {
        case 0: *q = *m; break; case 1: *m = *q; break; case 2: t = *q; *q = *m; *m = t; break;
        default: if (*q != *m) { rr[0] |= 0x20; goto stop; }
        }
        if (!(fix & 128)) a++; if (!(fix & 64)) b++;
    }
    rr[0] |= 0x40;
stop:
    if (c & 32) { u8 s = rr[0]; memcpy(rr, keep, 16); rr[0] = s; return; }
    rr[4] = a; rr[5] = a >> 8; rr[6] = b; rr[7] = b >> 8; rr[8] = b >> 16; rr[9] = n ? n : 1; rr[10] = n >> 8;
}
/* registers: 0 status, 1 command, 2-3 C128, 4-6 REU, 7-8 length, 9 interrupts, A which addresses stand still */
static const u8 rmap[16] = { 0, 1, 4, 5, 6, 7, 8, 9, 10, 11, 15, 12, 12, 12, 12, 12 };

/* ------------------------------------------------------------------ input and output */
static u8 sid[32]; static long unknown;
static void out(u16 a, u8 v) {
    if (a == 0xD600) { vsel = v & 63; return; }
    if (a == 0xD601) { vwrite(v); return; }
    if (a >> 8 == 0xDC || a >> 8 == 0xDD) {
        int i = a >> 8 & 1; struct cia *c = ci + i; int r = a & 15; csync(i);
        switch (r) {
        case 0: c->pra = v; if (!i) kpa = v; break; case 1: c->prb = v; break; case 2: c->ddra = v; break; case 3: c->ddrb = v; break;
        case 4: case 6: c->t[(r - 4) / 2].latch = (c->t[(r - 4) / 2].latch & 0xFF00) | v; break;
        case 5: case 7: { struct timer *t = c->t + (r - 5) / 2; t->latch = (t->latch & 255) | v << 8; if (!t->run) t->cnt = t->latch; } break;
        case 8: case 9: case 10: case 11: todset(c, r - 8, v); break;
        case 13: if (v & 128) c->mask |= v & 31; else c->mask &= ~v; break;
        case 14: case 15: { struct timer *t = c->t + r - 14; if (v & 16) t->cnt = t->latch; t->run = v & 1; t->one = v & 8; if (r == 15) { c->chain = v & 64; c->crb = v & ~16; } else c->cra = v & ~16; } break;
        }
        csync(i); return;
    }
    if (a == 0xD02F) { kext = v; return; }
    if (a >> 8 == 0xD5) {
        int r = a & 255;
        if (r == 0) cr = v; else if (r < 5) pcr[r - 1] = v; else if (r == 6) rcr = v;
        else if (r > 6 && r < 11) { ptr[r - 7] = v; if (r == 7) { p0p = v; p0b = ptr[1] & 1; } if (r == 9) { p1p = v; p1b = ptr[3] & 1; } }
        map(); return;
    }
    if (a >> 8 == 0xDF && reu) { int r = a & 15; if (r == 1) reugo(v); else if (r) rr[rmap[r]] = v; return; }
    if (a >> 8 == 0xD4) { sid[a & 31] = v; return; }
    if (a >> 8 != 0xD0) unknown++;
}
static u8 in(u16 a) {
    if (a == 0xD600) { u64 f = SEC / HZ; return 0x81 | (PHI % f > f * 4 / 5 ? 0x20 : 0); }
    if (a == 0xD601) return vread();
    if (a >> 8 == 0xDC || a >> 8 == 0xDD) {
        int i = a >> 8 & 1; struct cia *c = ci + i; int r = a & 15; u8 v; csync(i);
        switch (r) {
        case 0: return i ? c->pra | 0xC0 : c->pra; case 1: return i ? 0xFF : krows(); case 2: return c->ddra; case 3: return c->ddrb;
        case 4: case 6: return c->t[(r - 4) / 2].cnt; case 5: case 7: return c->t[(r - 5) / 2].cnt >> 8;
        case 8: case 9: case 10: case 11: return todrd(c, r - 8);
        case 13: v = c->icr | (c->icr & c->mask ? 128 : 0); c->icr = 0; return v;
        case 14: return c->cra; case 15: return c->crb; default: return 0;
        }
    }
    if (a >> 8 == 0xD5) { int r = a & 255; return r == 0 ? cr : r < 5 ? pcr[r - 1] : r == 5 ? 0xB0 : r == 6 ? rcr : r < 11 ? ptr[r - 7] : 0x20; }
    if (a >> 8 == 0xDF) { int r = a & 15; u8 v; if (!reu) return 0xFF; v = rr[rmap[r]]; if (r == 0) { rr[0] = 0; return v | 0x10; } return r == 6 && reusize <= 512 << 10 ? v | 0xF8 : v; }
    if (a >> 8 == 0xD4) return a == 0xD419 ? pot[0] : a == 0xD41A ? pot[1] : a == 0xD41B ? cyc >> 7 : 0;
    if (a >> 8 == 0xD0) { int l = PHI / 63 % 312; return a == 0xD012 ? l : a == 0xD011 ? l >> 1 & 128 : a == 0xD02F ? kext : 0xFF; }
    unknown++; return 0xFF;
}

/* ------------------------------------------------------------------ disk images */
static struct disk { char *name; u8 *d; long n; int dirty, known; } dk[32];
static long where(struct disk *k, int t, int s) {
    static const u8 z[4] = { 21, 19, 18, 17 }; long o = 0;
    if (!k->d || s < 0) return -1;
    if (k->n >= 819200) return t < 1 || t > 80 || s > 39 ? -1 : ((t - 1) * 40L + s) * 256;
    if (t < 1 || t > (k->n > 200000 ? 70 : 35)) return -1;
    if (t > 35) { o = 683; t -= 35; }
    for (int i = 1; i < t; i++) o += z[i < 18 ? 0 : i < 25 ? 1 : i < 31 ? 2 : 3];
    return s >= z[t < 18 ? 0 : t < 25 ? 1 : t < 31 ? 2 : 3] ? -1 : (o + s) * 256;
}
static u8 *sect(int dev, int t, int s) { long o = dev < 32 ? where(dk + dev, t, s) : -1; return o < 0 || o + 256 > dk[dev].n ? 0 : dk[dev].d + o; }
static int insert(int dev, const char *name) {
    FILE *f = fopen(name, "rb"); struct disk *k = dk + dev; if (!f) { perror(name); return 0; }
    fseek(f, 0, SEEK_END); k->n = ftell(f); rewind(f); k->d = realloc(k->d, k->n + 1);
    if (fread(k->d, 1, k->n, f) != (size_t)k->n) k->n = 0;
    fclose(f); k->name = strdup(name); k->dirty = k->known = 0; return 1;
}
static int saving;
static void savedisks(void) {
    for (int i = 0; i < 32; i++) if (dk[i].dirty && saving) { FILE *f = fopen(dk[i].name, "wb"); if (!f || fwrite(dk[i].d, 1, dk[i].n, f) != (size_t)dk[i].n) perror(dk[i].name); if (f) fclose(f); dk[i].dirty = 0; }
}
/* a file of the disk's CBM directory (the system's own): its bytes, NULL if it is not there */
static u8 *cbmfile(int dev, const char *name, long *len) {
    int t = dk[dev].n >= 819200 ? 40 : 18, s = dk[dev].n >= 819200 ? 3 : 1, l = strlen(name); u8 *p, *b = 0;
    for (int n = 0; t && n < 300 && (p = sect(dev, t, s)); n++) {
        for (int e = 2; e < 256; e += 32) if ((p[e] & 7) && !memcmp(p + e + 3, name, l) && (l == 16 || p[e + 3 + l] == 0xA0)) {
            t = p[e + 1]; s = p[e + 2]; *len = 0;
            while (t && *len < 70000 && (p = sect(dev, t, s))) { int k = p[0] ? 254 : p[1] - 1; b = realloc(b, *len + 256); memcpy(b + *len, p + 2, k); *len += k; t = p[0]; s = p[1]; }
            return b;
        }
        t = p[0]; s = p[1];
    }
    return 0;
}

/* ------------------------------------------------------------------ an 8502, for the programs that bring code for it */
static u8 rd65(u16 a) { return a >> 12 == 13 ? in(a) : rd(a); }
static void wr65(u16 a, u8 v) { if (a >> 12 == 13) out(a, v); else wr(a, v); }
/* Of the KERNAL (the ROM is in: CR bits 4, 5 are 0) only what asks a drive for its status line; the others do nothing. -> carry */
static int kernal(u16 at, u8 *a, u8 x, u8 y) {
    static int dev, sa, in, pos; static char line[64];
    switch (at) {
    case 0xFFBA: dev = x & 31; sa = y; return 0;                                    /* SETLFS */
    case 0xFFC0: pos = 0; snprintf(line, sizeof line, "73,CPM128 %s,00,00\r", dk[dev].n >= 819200 ? "1581" : dk[dev].n >= 200000 ? "1571" : "1541"); return sa != 15 || !dk[dev].d;     /* OPEN */
    case 0xFFC6: in = 1; return 0;                                                  /* CHKIN */
    case 0xFFCC: in = 0; return 0;                                                  /* CLRCHN */
    case 0xFFCF: *a = in && line[pos] ? line[pos++] : 13; return 0;                 /* CHRIN */
    case 0xFFB7: *a = in && line[pos] ? 0 : 0x40; return 0;                         /* READST */
    }
    return 0;
}
static void run8502(u16 pc) {
    u8 a = 0, x = 0, y = 0, s = 0xFF, c = 0, n = 0, z = 0, v = 0, dm = 0; int depth = 0;
#define NZ(q) (n = (u8)(q) >> 7, z = !(u8)(q))
#define PU(q) (wr(0x100 + s, q), s--)
#define PO() (s++, rd(0x100 + s))
    for (long k = 0; ; k++) {
        u8 op = rd(pc), b = rd(pc + 1), g = op >> 5; u16 w = b | rd(pc + 2) << 8, ea = 0; int t, imm = 0, len = 2, by = (op & 0xDF) == 0x96 || (op & 0xDF) == 0x9E;
        if (k > 20000000) die("the 8502 does not come back");
        cyc += 3;
        if ((op & 31) == 16) { int f[4] = { n, v, c, z }; pc += 2; if (f[op >> 6] == (op >> 5 & 1)) pc += (int8_t)b; continue; }
        switch (op) {
        case 0x20: if (w >= 0xFF47 && !(cr & 0x30)) { c = kernal(w, &a, x, y); NZ(a); pc += 3; continue; }
            PU((pc + 2) >> 8); PU((u8)(pc + 2)); pc = w; depth++; continue;
        case 0x4C: pc = w; continue; case 0x6C: pc = rd(w) | rd(w + 1) << 8; continue;
        case 0x60: if (!depth--) return; pc = PO(); pc |= PO() << 8; pc++; continue;
        case 0x08: PU(n << 7 | v << 6 | 0x30 | dm << 3 | z << 1 | c); pc++; continue;
        case 0x28: t = PO(); n = t >> 7; v = t >> 6 & 1; dm = t >> 3 & 1; z = t >> 1 & 1; c = t & 1; pc++; continue;
        case 0x48: PU(a); pc++; continue; case 0x68: a = PO(); NZ(a); pc++; continue;
        case 0x18: c = 0; pc++; continue; case 0x38: c = 1; pc++; continue; case 0xB8: v = 0; pc++; continue;
        case 0x58: case 0x78: case 0xEA: pc++; continue; case 0xD8: dm = 0; pc++; continue; case 0xF8: dm = 1; pc++; continue;
        case 0xAA: x = a; NZ(x); pc++; continue; case 0xA8: y = a; NZ(y); pc++; continue; case 0xBA: x = s; NZ(x); pc++; continue;
        case 0x8A: a = x; NZ(a); pc++; continue; case 0x98: a = y; NZ(a); pc++; continue; case 0x9A: s = x; pc++; continue;
        case 0xCA: x--; NZ(x); pc++; continue; case 0xE8: x++; NZ(x); pc++; continue; case 0x88: y--; NZ(y); pc++; continue; case 0xC8: y++; NZ(y); pc++; continue;
        case 0x0A: c = a >> 7; a <<= 1; NZ(a); pc++; continue; case 0x4A: c = a & 1; a >>= 1; NZ(a); pc++; continue;
        case 0x2A: t = a << 1 | c; c = a >> 7; a = t; NZ(a); pc++; continue; case 0x6A: t = a >> 1 | c << 7; c = a & 1; a = t; NZ(a); pc++; continue;
        }
        switch (op >> 2 & 7) {
        case 0: if (op & 1) { t = (u8)(b + x); ea = rd(t) | rd((u8)(t + 1)) << 8; } else imm = 1; break;
        case 1: ea = b; break; case 2: imm = 1; break; case 3: ea = w; len = 3; break;
        case 4: ea = (rd(b) | rd((u8)(b + 1)) << 8) + y; break; case 5: ea = (u8)(b + (by ? y : x)); break;
        case 6: ea = w + y; len = 3; break; default: ea = w + (by ? y : x); len = 3;
        }
        if ((op & 3) == 3 || (dm && (op & 1) && (g == 3 || g == 7)) || ((op & 3) == 0 && g < 4 && g != 1) || (imm && !(op & 1) && g < 5)) { fprintf(stderr, "8502 at %04X: %02X\n", pc, op); die("an 8502 instruction this does not know"); }
        pc += len;
        if (g == 4) { wr65(ea, op & 1 ? a : op & 2 ? x : y); continue; }
        t = imm ? b : rd65(ea);
        if (op & 1) switch (g) {
            case 0: a |= t; NZ(a); break; case 1: a &= t; NZ(a); break; case 2: a ^= t; NZ(a); break; case 5: a = t; NZ(a); break;
            case 6: t = a - t; c = t >= 0; NZ(t); break; case 7: t ^= 255; /* fall through */
            default: { int q = a + t + c; v = (~(a ^ t) & (a ^ q)) >> 7 & 1; c = q > 255; a = q; NZ(a); }
        } else if (op & 2) switch (g) {
            case 0: c = t >> 7; t <<= 1; goto put; case 1: { int q = t << 1 | c; c = t >> 7; t = q; } goto put;
            case 2: c = t & 1; t >>= 1; goto put; case 3: { int q = t >> 1 | c << 7; c = t & 1; t = q; } goto put;
            case 5: x = t; NZ(x); break; case 6: t--; goto put; default: t++;
        put: t &= 255; NZ(t); wr65(ea, t);
        } else switch (g) {
            case 1: n = t >> 7; v = t >> 6 & 1; z = !(a & t); break; case 5: y = t; NZ(y); break;
            case 6: t = y - t; c = t >= 0; NZ(t); break; default: t = x - t; c = t >= 0; NZ(t);
        }
    }
}

/* ------------------------------------------------------------------ BIOS8502's commands (src/boot/bios8502.s) */
static FILE *printer; static u64 dtouched; static long ncmd[16];
static int ended, stopped;
static void b85(void) {
    u8 *m = ram[0] + 0xFD08, *d = m + 1, *p; int dev = d[0] & 31;
    if (!memcmp(ram[0] + 0x2600, "\x78\xA2\xFF\x9A", 4)) { ended = stopped = 1; return; }     /* REBOOT.COM (reboot.inc) put this over BIOS8502 */
    if (m[0] < 16) ncmd[m[0]]++;
    if (m[0] > 1 && m[0] != 4 && m[0] < 10) { dtouched = cyc; ndisk++; }
    switch (m[0]) {
    case 1: d[0] = 0x73; break;                                 /* the 8502's port: CAPS LOCK is up */
    case 2: p = sect(dev, d[1], d[2]); d[3] = !p; if (p) memcpy(ram[0] + 0xFE00, p, 256); cyc += 2000; break;
    case 3: p = sect(dev, d[1], d[2]); d[3] = !p; if (p) { memcpy(p, ram[0] + 0xFE00, 256); dk[dev].dirty = 1; } cyc += 2000; break;
    case 4: if (reu) reugo(d[0]); break;
    case 5: d[4] = dk[dev].known; d[3] = !dk[dev].d || dk[dev].n < 200000 ? 0xFF : dk[dev].n >= 819200 ? 0x20 : 0x10; dk[dev].known = dk[dev].d != 0; break;
    case 6: case 7: case 8: case 9: d[3] = 1; d[6] = dk[dev].d ? '7' : '?'; d[7] = dk[dev].d ? '4' : '?'; break;    /* CBM files: not yet */
    case 10: if (printer) putc(d[0], printer); break;
    case 12: d[0] = 0; break;
    case 13: case 14: on8502 = 1; map(); run8502(m[0] == 13 ? 0x0D00 : d[0] | d[1] << 8); on8502 = 0; map(); break;
    }
}

/* ------------------------------------------------------------------ the start: what the boot sector does */
static const u8 *bfind(const u8 *b, int n, const char *q, int l) { for (int i = 0; i + l <= n; i++) if (!memcmp(b + i, q, l)) return b + i; return 0; }
static void die(const char *s) { fflush(stdout); fprintf(stderr, "cpm128: %s (PC %04X SP %04X AF %02X%02X BC %04X DE %04X HL %04X CR %02X)\n", s, PC, SP, A_, FL, rBC, rDE, rHL, cr); exit(3); }
static void loadcbm(const char *name, int bank) {
    long n; u8 *f = cbmfile(8, name, &n); int a;
    if (!f || n < 3) { fprintf(stderr, "cpm128: %s is not on the disk\n", name); exit(2); }
    a = f[0] | f[1] << 8; if (a + n - 2 > 65536) n = 65538 - a;
    memcpy(ram[bank] + a, f + 2, n - 2); free(f);
}
static void charrom(const char *name) {
    static const char *tries[] = { "roms/chargen", "/Applications/vice-x86-64-sdl2-3.10/VICE.app/Contents/Resources/share/vice/C128/chargen-390059-01.bin",
        "/usr/share/vice/C128/chargen-390059-01.bin", "/usr/local/share/vice/C128/chargen-390059-01.bin", 0 };
    static u8 r[8192]; FILE *f = name ? fopen(name, "rb") : 0; size_t n;
    for (int i = 0; !f && tries[i]; i++) f = fopen(tries[i], "rb");
    if (!f) return;
    n = fread(r, 1, 8192, f); fclose(f); if (n != 8192 && n != 4096) return;
    for (int i = 0; i < 512; i++) memcpy(vm + 0x2000 + i * 16, r + n - 4096 + i * 8, 8);      /* as the KERNAL does */
}
/* the Z80's ROM is in the KERNAL's, at D000. Our system never needs it: a program that gets there has lost its way */
static void bootrom(void) {
    static const char *tries[] = { "roms/kernal", "/Applications/vice-x86-64-sdl2-3.10/VICE.app/Contents/Resources/share/vice/C128/kernal-318020-05.bin",
        "/usr/share/vice/C128/kernal-318020-05.bin", "/usr/local/share/vice/C128/kernal-318020-05.bin", 0 };
    FILE *f = 0; for (int i = 0; !f && tries[i]; i++) f = fopen(tries[i], "rb");
    if (f) { fseek(f, 0x1000, SEEK_SET); if (fread(z80rom, 1, 4096, f) != 4096) memset(z80rom, 0xFF, 4096); fclose(f); }
}
static void boot(const char *rom) {
    static const u8 v[38] = { 126, 80, 102, 73, 38, 224, 25, 32, 0, 231, 32, 7, 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 120, 8, 32, 71, 240, 0, 47, 7, 0, 0, 0, 0, 125, 100, 5 };
    const u8 *s = dk[8].d, *c = s ? bfind(s, 512, "\x78\xA9\x3E\x8D\x00\xFF\xA9\xB0", 8) : 0, *r = s ? bfind(s, 256, "\x8D\x06\xD5", 3) : 0; long n; u8 *f; int c3;
    if (!c || !r) { fprintf(stderr, "cpm128: no boot sector of ours on this disk\n"); exit(2); }
    memset(z80rom, 0xFF, 4096); bootrom(); z80init(); memcpy(vr, v, sizeof v); charrom(rom);
    f = cbmfile(8, "CPM3.SYS", &n); c3 = f != 0; free(f);
    loadcbm("BIOS8502", 0); loadcbm(c3 ? "CPM3.SYS" : "CPM22.SYS", !c3);
    pcr[0] = 0x3F; pcr[1] = 0x7F; pcr[2] = 0x3E; pcr[3] = 0x7E; rcr = r[-1]; cr = 0x3E; map();
    ram[0][0xFD04] = 0; memcpy(ram[0] + 0xFFD0, c, 0x30);
    PC = 0xFFEE; SP = 0xFF00;
}

/* ------------------------------------------------------------------ running */
static u64 steps; static u16 last[64]; static int lastn; static u32 *prof;
static void regs(FILE *f) {
    fprintf(f, "PC %04X SP %04X AF %02X%02X BC %04X DE %04X HL %04X IX %04X IY %04X CR %02X %s\n", PC, SP, A_, FL, rBC, rDE, rHL, XY[0], XY[1], cr, iff1 ? "EI" : "DI");
    fprintf(f, "  before:"); for (int i = 16; i > 0; i--) fprintf(f, " %04X", last[(lastn - i) & 63]); putc('\n', f);
    fprintf(f, "  stack:"); for (int i = 0; i < 12; i++) fprintf(f, " %04X", rd16(SP + i * 2)); putc('\n', f);
}
static void told(u16 a, u8 v) { printf("%04X <- %02X by %04X (bank %d)\n", a, v, last[(lastn - 1) & 63], cr >> 6 & 1); }
static void run(u64 until) {
    while (cyc < until && !stopped) {
        if (cyc >= next) csync(0);
        if ((ci[0].icr & ci[0].mask) && iff1 && !eidly) irq();
        if (halted) { if (!iff1) die("halted"); if (next > until) { cyc = until; return; } if (cyc < next) cyc = next; continue; }
        if (PC == 0xFFE6) { b85(); PC = 0xFFEE; continue; }
        if (dbgmap[PC] & 1) { static u64 at; if (at != steps) { at = steps; printf("stop: "); regs(stdout); stopped = 1; return; } }
        if (PC == constpc) polls++;
        last[lastn++ & 63] = PC; if (prof) prof[(cr >> 6 & 1) << 16 | PC]++;
        steps++; step();
    }
}

/* ------------------------------------------------------------------ what is on the screen */
static const u8 rgb[16][3] = { { 0, 0, 0 }, { 85, 85, 85 }, { 0, 0, 170 }, { 85, 85, 255 }, { 0, 170, 0 }, { 85, 255, 85 }, { 0, 170, 170 }, { 85, 255, 255 },
    { 170, 0, 0 }, { 255, 85, 85 }, { 170, 0, 170 }, { 255, 85, 255 }, { 170, 85, 0 }, { 255, 255, 85 }, { 170, 170, 170 }, { 255, 255, 255 } };
static const u8 x256[16] = { 16, 240, 19, 63, 34, 83, 37, 87, 124, 203, 127, 207, 130, 227, 250, 231 };
static int cheight(void) { return (vr[9] & 31) + 1; }
static u16 fontat(int alt) { return (vr[28] & 0xE0) << 8 | (alt ? 0x1000 : 0); }
/* any other glyph: the quarters of its cell that are mostly set */
static const char *quarters(const u8 *g) {
    static const char *q[16] = { " ", "▘", "▝", "▀", "▖", "▌", "▞", "▛", "▗", "▚", "▐", "▜", "▄", "▙", "▟", "█" };
    int n[4] = { 0 }, m = 0, most = 0;
    for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) if (g[y] >> (7 - x) & 1) n[(y > 3) * 2 + (x > 3)]++;
    for (int i = 0; i < 4; i++) if (n[i] > most) most = n[i];
    for (int i = 0; i < 4; i++) if (n[i] >= 6 || (n[i] && n[i] == most)) m |= 1 << i;
    return q[m];
}
/* the glyphs of the second set and the special ones of the first as Unicode has them, or something like them */
static const char *glyph(int code, int alt, int *inv) {
    static const char *line[] = { " ", "─", "│", "┼", "┴", "┬", "┌", "└", "┐", "┘", "┤", "├" };
    static const char *mt[] = { "●", "○", "➤", "⧗", "✓", "☑", "☻", "☺", "←", "…", "↓", "↑", "▔", "↵", "█", "◀", "▶", "▼", "▲", "─", "⎣", "→", "▒", "▒", "[", "]", "▕", "◆", "═", "┼", "□", "▏" };
    static const char *tw[] = { "┌", "─", "┐", "│", "│", "└", "─", "┘", "[", "═", "]", "▒", "▒", "▒", "↑", "↓", "←", "→", "●", "♪", "▲", "▼", "◀", "▶", "☒", "◈", "◢" };
    static const char *cp[] = { "░", "▒", "▓", "│", "┤", "╡", "╢", "╖", "╕", "╣", "║", "╗", "╝", "╜", "╛", "┐", "└", "┴", "┬", "├", "─", "┼", "╞", "╟", "╚", "╔", "╩", "╦", "╠", "═", "╬", "╧",
        "╨", "╤", "╥", "╙", "╘", "╒", "╓", "╫", "╪", "┘", "┌", "█", "▄", "▌", "▐", "▀" };
    static char s[4][4]; static int k; char *q = s[k++ & 3]; u8 *g = vm + fontat(alt) + code * 16, any = 0;
    *inv = 0;
    for (int i = 0; i < 8; i++) any |= g[i];
    if (alt && code == 255) return "↖";
    if (alt && code >= 0x40 && code < 0x60) return mt[code - 0x40];
    if (alt && code >= 0x95 && code < 0xB0) return tw[code - 0x95];
    if (alt && code >= 0xB0 && code < 0xE0) return cp[code - 0xB0];
    if (alt) return quarters(g);
    if (code >= 0x80) {
        int i = 0; u8 *n = vm + fontat(0) + (code - 128) * 16; while (i < 8 && (g[i] ^ n[i]) == 255) i++;
        if (i == 8) { *inv = 1; code -= 128; }
        else { if (!any || code < 0xA0) return quarters(g); q[0] = 0xC0 | code >> 6; q[1] = 0x80 | (code & 63); q[2] = 0; return q; }
    }
    if (code < 12) return line[code]; if (code < 32) return quarters(g); if (code == 127) return any ? "▒" : " ";
    q[0] = code; q[1] = 0; return q;
}
struct cell { const char *s; u8 fg, bg, ul, bl; };
static int isgfx(void) { return vr[25] & 128 || cheight() < 6; }
static int nopointer;                                          /* live: this computer's own pointer shows (covered()) */
static void covered(int cell, int *ch, int *at);
static void cellat(int r, int c, struct cell *q) {
    int w = vr[1] + vr[27], a = (vr[12] << 8 | vr[13]) + r * w + c, b = (vr[20] << 8 | vr[21]) + r * w + c, at = vr[25] & 64 ? vm[b & 65535] : vr[26] >> 4, ch = vm[a & 65535], rev, inv; u8 t;
    if (vr[25] & 64) covered(a, &ch, &at);
    q->s = glyph(ch, at >> 7, &inv);
    if (nopointer && ch == 0xFF && at & 128) q->s = "⧗";      /* the one pointer that is shown: busy */ q->fg = at & 15; q->bg = vr[26] & 15; q->ul = at >> 5 & 1; q->bl = at >> 4 & 1;
    rev = (at >> 6 & 1) ^ inv ^ (vr[24] >> 6 & 1); if (rev) { t = q->fg; q->fg = q->bg; q->bg = t; }
    if (!strcmp(q->s, " ")) q->fg = 7;                          /* it does not show */
}
static void line(int r, char *o, int trim) {
    struct cell q; char *e = o;
    for (int c = 0; c < vr[1]; c++) { cellat(r, c, &q); o += sprintf(o, "%s", q.s); if (strcmp(q.s, " ")) e = o; }
    *(trim ? e : o) = 0;
}
static void text(FILE *f) {
    char b[1024]; int n = 0;
    if (isgfx()) { fprintf(f, "(a picture)\n"); return; }
    for (int r = 0; r < vr[6]; r++) { line(r, b, 1); if (!*b) { n++; continue; } while (n) { putc('\n', f); n--; } fprintf(f, "%s\n", b); }
}
static int onscreen(const char *s) { char b[1024]; if (isgfx()) return 0; for (int r = 0; r < vr[6]; r++) { line(r, b, 0); if (strstr(b, s)) return 1; } return 0; }
static int wide(void) { return vr[1] * 8 * (vr[25] & 16 ? 2 : 1); }
static int high(void) { return vr[6] * cheight(); }
/* Live, this computer's own pointer shows where the mouse is: the cell under the C128's is shown as the BIOS keeps it (bank0.z80:
   MSFLG bit 1, MSADR; MSHAPE, MX ... MCHR, MATR around each other). Not under the hourglass: that one says something */
static void covered(int cell, int *ch, int *at) {
    int shape = mxa < 0 ? 0 : ram[mxb][mxa - 1];
    if (!nopointer || mxa < 0 || (ram[0][0xFD02] | ram[0][0xFD03] << 8) != (cell & 65535) || shape == 5) return;
    if (*ch != 0xFF && !(shape == 1 && ram[0][0xFD01] & 2)) return;    /* (FFh: also while it is half drawn; the block has no character) */
    *ch = ram[mxb][mxa + 10]; *at = ram[mxb][mxa + 11];
}
static int dark;                        /* live: the half of the time when what blinks is off */
static void pixels(int y, u8 *o) {
    int w = vr[1] + vr[27], h = cheight(), r = y / h, l = y % h, twice = vr[25] & 16 ? 2 : 1, cur = vr[14] << 8 | vr[15], on = (vr[10] >> 5 & 3) != 1 && !(vr[10] & 64 && dark);
    int lace = (vr[8] & 3) == 3 && vr[25] & 128;               /* as VICE 3.10 was seen to do it: docs/VDCMODES.md "Interlaced" */
    for (int c = 0; c < vr[1]; c++) {
        int at = vr[25] & 64 ? vm[((vr[20] << 8 | vr[21]) + (lace && y >= h ? r + 1 + (y & 1) * vr[6] : lace ? (y & 1) * (vr[6] + 1) : r) * w + c) & 65535] : vr[26] >> 4, a = (vr[12] << 8 | vr[13]) + r * w + c, fg, bg = vr[26] & 15, ch = vm[a & 65535]; u8 b;
        if (nopointer && vr[25] & 64 && !(vr[25] & 128)) covered(a, &ch, &at);
        fg = at & 15;
        if (vr[25] & 128) { a = (vr[12] << 8 | vr[13]) + (lace ? (y >> 1) + (y & 1 ? (vr[6] + 1) * h / 2 : 0) + h / 2 - 1 : y) * w + c; b = vm[a & 65535]; if (vr[25] & 64) { bg = at >> 4; } }
        else {
            b = l > (vr[23] & 31) ? 0 : vm[(fontat(vr[25] & 64 ? at >> 7 : 0) + ch * (h > 16 ? 32 : 16) + l) & 65535];
            if (vr[25] & 64) { if (at & 32 && l == (vr[29] & 31)) b = 255; if (at & 16 && dark) b = 0; if (at & 64) b = ~b; }
            if (on && (a & 65535) == cur && l >= (vr[10] & 31) && l <= (vr[11] & 31)) b = ~b;
        }
        if (vr[24] & 64) b = ~b;
        for (int i = 0; i < 8; i++) for (int k = 0; k < twice; k++) *o++ = b >> (7 - i) & 1 ? fg : bg;
    }
}
/* a PNG of palette colours, not compressed */
static u32 crct[256]; static u32 crc(u32 c, const u8 *p, long n) { while (n--) c = crct[(c ^ *p++) & 255] ^ c >> 8; return c; }
static void be(u8 *p, u32 v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }
static void chunk(FILE *f, const char *t, const u8 *d, u32 n) { u8 b[8]; u32 c; be(b, n); memcpy(b + 4, t, 4); fwrite(b, 1, 8, f); fwrite(d, 1, n, f); c = crc(crc(~0u, b + 4, 4), d, n); be(b, ~c); fwrite(b, 1, 4, f); }
/* deflate, the little that these pictures need: repeats of the last byte or of the line above, in the fixed code */
static u8 *zq; static u32 zb; static int zn;
static void bits(u32 v, int n) { zb |= v << zn; zn += n; while (zn > 7) { *zq++ = zb; zb >>= 8; zn -= 8; } }
static void huff(u32 v, int n) { u32 t = 0; for (int i = 0; i < n; i++) t |= (v >> i & 1) << (n - 1 - i); bits(t, n); }
static void symbol(int v) { if (v < 144) huff(48 + v, 8); else if (v < 256) huff(400 + v - 144, 9); else if (v < 280) huff(v - 256, 7); else huff(192 + v - 280, 8); }
static void repeat(int len, int dist) {
    int c = 0, e = 0, b = 3; if (len == 258) symbol(285); else { while (len >= b + (1 << e)) { b += 1 << e; c++; e = c < 4 ? 0 : c / 4 - 1; } symbol(257 + c); bits(len - b, e); }
    c = e = 0; b = 1; while (dist >= b + (1 << e)) { b += 1 << e; c++; e = c < 2 ? 0 : c / 2 - 1; } huff(c, 5); bits(dist - b, e);
}
/* the lines y0 to y1 as a .PNG, each dot kx wide and ky high */
static void pngto(FILE *f, int y0, int y1, int kx, int ky) {
    int w = wide() * kx, line = (w + 1) / 2 + 1; long n = (long)line * (y1 - y0) * ky; u8 hd[13] = { 0 }, pal[48], *raw = calloc(1, n + 1), *z = malloc(n * 2 + 64); u32 s1 = 1, s2 = 0;
    static u8 px[2560 * 4];
    if (!crct[1]) for (int i = 0; i < 256; i++) { u32 c = i; for (int j = 0; j < 8; j++) c = c & 1 ? 0xEDB88320u ^ c >> 1 : c >> 1; crct[i] = c; }
    for (int y = 0; y < (y1 - y0) * ky; y++) {
        u8 *q = raw + (long)y * line + 1; if (y % ky) { memcpy(q, q - line, line - 1); continue; }
        pixels(y0 + y / ky, px); for (int x = 0; x < w; x++) q[x >> 1] |= px[x / kx] << (x & 1 ? 0 : 4);
    }
    for (long i = 0; i < n; i++) { s1 = (s1 + raw[i]) % 65521; s2 = (s2 + s1) % 65521; }
    zq = z; zb = zn = 0; *zq++ = 0x78; *zq++ = 1; bits(1, 1); bits(1, 2);
    for (long i = 0; i < n; ) {
        int best = 0, dist = 0, ds[2] = { 1, line };
        for (int k = 0; k < 2; k++) { int l = 0; if (i < ds[k]) continue; while (l < 258 && i + l < n && raw[i + l] == raw[i + l - ds[k]]) l++; if (l > best) { best = l; dist = ds[k]; } }
        if (best > 2) { repeat(best, dist); i += best; } else symbol(raw[i++]);
    }
    symbol(256); bits(0, 7); be(zq, s2 << 16 | s1); zq += 4;
    be(hd, w); be(hd + 4, (y1 - y0) * ky); hd[8] = 4; hd[9] = 3; for (int i = 0; i < 48; i++) pal[i] = rgb[i / 3][i % 3];
    fwrite("\x89PNG\r\n\x1a\n", 1, 8, f); chunk(f, "IHDR", hd, 13); chunk(f, "PLTE", pal, 48); chunk(f, "IDAT", z, zq - z); chunk(f, "IEND", z, 0); free(raw); free(z);
}
static int png(const char *name) { FILE *f = fopen(name, "wb"); if (!f) { perror(name); return 0; } pngto(f, 0, high(), 1, 2); fclose(f); return 1; }

/* ------------------------------------------------------------------ keys by name */
static const struct { const char *n; u8 k, m; } names[] = { { "UP", 0x53, 0 }, { "DOWN", 0x54, 0 }, { "LEFT", 0x55, 0 }, { "RIGHT", 0x56, 0 }, { "F1", 4, 0 }, { "F2", 4, 1 }, { "F3", 5, 0 }, { "F4", 5, 1 },
    { "F5", 6, 0 }, { "F6", 6, 1 }, { "F7", 3, 0 }, { "F8", 3, 1 }, { "HELP", 0x40, 0 }, { "HOME", 0x33, 0 }, { "CLR", 0x33, 1 }, { "ESC", 0x48, 0 }, { "TAB", 0x43, 0 }, { "RETURN", 1, 0 }, { "DEL", 0, 0 },
    { "INST", 0, 1 }, { "STOP", 0x3F, 0 }, { "SPACE", 0x3C, 0 }, { "LF", 0x4B, 0 }, { "ENTER", 0x4C, 0 }, { "NOSCROLL", 0x57, 0 }, { 0, 0, 0 } };
static int keyname(const char *s) {
    int m = 0, k = -1; char t[2] = { 0 };
    for (;;) { if (!strncmp(s, "C=", 2) && s[2]) { m |= CBM; s += 2; } else if (!strncmp(s, "ALT-", 4)) { m |= ALT; s += 4; } else if (!strncmp(s, "CTRL-", 5)) { m |= CTRL; s += 5; } else if (!strncmp(s, "SHIFT-", 6)) { m |= SHIFT; s += 6; } else break; }
    for (int i = 0; names[i].n; i++) if (!strcmp(names[i].n, s)) { k = names[i].k; m |= names[i].m; }
    if (k < 0 && strlen(s) == 1) { if (ktab < 0) learn(); t[0] = m & (CBM | CTRL | ALT) ? tolower(*s) : *s; if (ktab >= 0) for (int i = 0; i < 0x58 && k < 0; i++) for (int j = 0; j < 2; j++) if (ram[ktb][ktab + i * 2 + j] == (u8)t[0]) { k = i; m |= j; break; } }
    if (k < 0) return 0;
    presskey(k, m); return 1;
}

/* ------------------------------------------------------------------ scripts */
static const char *sname; static int lineno, bad;
static void fail(const char *w, const char *s) { printf("%s:%d: %s%s\n", sname, lineno, w, s); text(stdout); bad = 1; }
/* until the program waits for a key: for half a second it asks for one, and there is no disk, no key, nothing new on the screen */
static int settle(double max) {
    u64 end = cyc + (u64)(max * 2 * SEC), q, q0 = 0; long p0 = polls;
    learn();                               /* anew each time: while booting, the BIOS is still in other places */
    for (;;) {
        run(cyc + SEC / 25); if (stopped) return 1;
        q = vtouched > dtouched ? vtouched : dtouched; if (ktouched > q) q = ktouched;
        if (q != q0) { q0 = q; p0 = polls; if (constpc < 0) learn(); }
        if (typed() && mtx < 0 && cyc > q + SEC * 9 / 10 && polls > p0 + 10) return 1;
        if (cyc > end) return 0;
    }
}
static int unesc(const char *s, u8 *o) {
    int n = 0;
    while (*s) {
        if (*s != '\\') { o[n++] = *s++; continue; }
        s++;
        switch (*s) { case 'r': case 'n': o[n++] = 13; s++; break; case 'e': o[n++] = 27; s++; break; case 't': o[n++] = 9; s++; break; case 0: break;
        case 'x': { char h[3] = { s[1], s[1] ? s[2] : 0, 0 }; o[n++] = strtol(h, 0, 16); s += 1 + strlen(h); } break; default: o[n++] = *s++; }
    }
    return n;
}
static void mouseto(int c, int r) { mtx = c * 320 / (vr[1] ? vr[1] : 80) + 1; mty = r * 8 + 3; mleft = 200; }
static void seconds(double s) { run(cyc + (u64)(s * 2 * SEC)); }
static int script(FILE *f) {
    char l[1024], w[32], *a; int n, c, r, c2, r2;
    while (!bad && fgets(l, sizeof l, f)) {
        lineno++; l[strcspn(l, "\r\n")] = 0; for (a = l; isspace((u8)*a); a++) { }
        if (!*a || *a == '#') continue;
        n = 0; if (sscanf(a, "%31s%n", w, &n) < 1) continue; a += n; if (*a) a++;
        stopped = 0;
        if (!strcmp(w, "type")) { u8 b[1024]; n = unesc(a, b); for (int i = 0; i < n; i++) presschar(b[i]); settle(300); }
        else if (!strcmp(w, "send")) { u8 b[1024]; n = unesc(a, b); for (int i = 0; i < n; i++) presschar(b[i]); }
        else if (!strcmp(w, "key")) { for (a = strtok(a, " "); a; a = strtok(0, " ")) if (!keyname(a)) fail("no such key: ", a); settle(300); }
        else if (!strcmp(w, "wait")) { if (!settle(*a ? atof(a) : 300)) fail("it does not come to rest", ""); }
        else if (!strcmp(w, "run")) seconds(atof(a));
        else if (!strcmp(w, "until")) { u64 end = cyc + 600ull * SEC; while (!onscreen(a) && cyc < end && !stopped) run(cyc + SEC / 25); if (!onscreen(a)) fail("it did not come: ", a); }
        else if (!strcmp(w, "expect")) { if (!onscreen(a)) fail("not on the screen: ", a); }
        else if (!strcmp(w, "without")) { if (onscreen(a)) fail("on the screen: ", a); }
        else if (!strcmp(w, "move") || !strcmp(w, "click") || !strcmp(w, "dclick") || !strcmp(w, "rclick") || !strcmp(w, "drag")) {
            if (sscanf(a, "%d %d", &c, &r) != 2) { fail("where? column row: ", a); break; }
            mouseto(c, r); settle(30);
            if (*w == 'd' && w[1] == 'r') { if (sscanf(a, "%*d %*d %d %d", &c2, &r2) != 2) { fail("to where? ", a); break; } buttons = 1; seconds(.2); mouseto(c2, r2); settle(30); buttons = 0; }
            else if (*w != 'm') for (int i = *w == 'd' ? 2 : 1; i--;) { if (*w != 'd' || !i) ask(w, -1); buttons = *w == 'r' ? 2 : 1; seconds(.1); buttons = 0; seconds(.1); }
            settle(300);
        }
        else if (!strcmp(w, "down")) { buttons = 1; seconds(.1); } else if (!strcmp(w, "up")) { buttons = 0; settle(300); }
        else if (!strcmp(w, "hold")) { holds = !strcmp(a, "SHIFT") ? 1 : !strcmp(a, "RSHIFT") ? 2 : 0; seconds(.1); }     /* a SHIFT key while the mouse does something */
        else if (!strcmp(w, "text")) { FILE *o = *a ? fopen(a, "w") : stdout; if (!o) { perror(a); return 1; } text(o); if (*a) fclose(o); }
        else if (!strcmp(w, "png")) { if (!png(a)) bad = 1; }
        else if (!strcmp(w, "disk")) { char p[900]; if (sscanf(a, "%d %899s", &c, p) != 2 || c < 4 || c > 30 || !insert(c, p)) fail("disk DEVICE IMAGE: ", a); }
        else if (!strcmp(w, "echo")) { puts(a); fflush(stdout); }
        else if (!strcmp(w, "break")) { c = strtol(a, 0, 16) & 65535; dbgmap[c] ^= 1; }
        else if (!strcmp(w, "watch")) { unsigned lo, hi; n = sscanf(a, "%x %x", &lo, &hi); if (n == 1) hi = lo; for (; n > 0 && lo <= hi && lo < 65536; lo++) dbgmap[lo] ^= 2; }
        else if (!strcmp(w, "regs")) regs(stdout);
        else if (!strcmp(w, "go")) seconds(*a ? atof(a) : 60);
        else if (!strcmp(w, "dump")) { unsigned at = 0, len = 128, b = 1; sscanf(a, "%x %x %x", &at, &len, &b); for (unsigned i = 0; i < len; i += 16) { printf("%04X", (at + i) & 65535); for (int j = 0; j < 16; j++) printf(" %02X", ram[b & 1][(at + i + j) & 65535]); puts(""); } }
        else if (!strcmp(w, "poke")) { unsigned at, v, b = 1; if (sscanf(a, "%x %x %x", &at, &v, &b) < 2) fail("poke ADDRESS BYTE [BANK]: ", a); else ram[b & 1][at & 65535] = v; }
        else if (!strcmp(w, "rom")) { if (badrom > 1) fail("the Z80 was in its ROM: a program has lost its way", ""); }
        else if (!strcmp(w, "time")) printf("%.3f\n", (double)cyc / 2 / SEC);
        else if (!strcmp(w, "quit")) break;
        else fail("unknown: ", w);
    }
    return bad;
}

/* ------------------------------------------------------------------ in a terminal */
static struct termios tio; static int raw, pictures;
static void untty(void) { if (raw) { raw = 0; if (pictures == 2) printf("\033_Ga=d,q=2\033\\"); tcsetattr(0, TCSANOW, &tio); printf("\033[?1003l\033[?1016l\033[?1006l\033[?25h\033[0m\033[?1049l"); fflush(stdout); } }
static double now(void) { struct timeval t; gettimeofday(&t, 0); return t.tv_sec + t.tv_usec / 1e6; }
static void colour(int fg, int bg) { printf("\033[38;5;%d;48;5;%dm", x256[fg], x256[bg]); }
static void paint(void) {
    static struct cell old[64][160]; static int was = -1, oldw, oldh, at = -2; struct cell q; int g = isgfx(), rows = g ? 25 : vr[6], cols = vr[1] > 160 ? 160 : vr[1], fg = -1, bg = -1, ul = -1, bl = -1, pr = -1, pc = -1;
    if (rows > 60) rows = 60;
    if (at != -1 && g) { printf("\033[?25l"); at = -1; }
    if (g != was || cols != oldw || rows != oldh) { if (at >= 0) at = -2; memset(old, 0, sizeof old); printf("\033[0;48;5;16m\033[2J"); was = g; oldw = cols; oldh = rows; }
    if (g) {                            /* a picture: two dots a character, each the most frequent colour there */
        static u8 px[1280 * 2]; int w = wide(), h = high(), cw = w / 80 ? w / 80 : 1;
        for (int r = 0; r < 25; r++) { u8 best[2][80];
            for (int k = 0; k < 2; k++) { static int n[80][16]; memset(n, 0, sizeof n); int y0 = (r * 2 + k) * h / 50, y1 = (r * 2 + k + 1) * h / 50; if (y1 == y0) y1++;
                for (int y = y0; y < y1; y++) { pixels(y, px); for (int x = 0; x < w && x / cw < 80; x++) n[x / cw][px[x]]++; }
                for (int c = 0; c < 80; c++) { int b = 0, t = 0; for (int i = 0; i < 16; i++) t += n[c][i]; for (int i = 1; i < 16; i++) if (n[c][i] * (i == (vr[26] & 15) ? 1 : 3) > n[c][b] * (b == (vr[26] & 15) || !b ? 1 : 3)) b = i; best[k][c] = t ? b : 0; } }
            for (int c = 0; c < 80; c++) { struct cell *o = &old[r][c]; if (o->s && o->fg == best[0][c] && o->bg == best[1][c]) continue; o->s = "▀"; o->fg = best[0][c]; o->bg = best[1][c]; printf("\033[%d;%dH", r + 1, c + 1); colour(o->fg, o->bg); printf("▀"); } }
        fflush(stdout); return;
    }
    for (int r = 0; r < rows; r++) for (int c = 0; c < cols; c++) {
        struct cell *o = &old[r][c]; cellat(r, c, &q);
        if (o->s && o->fg == q.fg && o->bg == q.bg && o->ul == q.ul && o->bl == q.bl && !strcmp(o->s, q.s)) continue;
        *o = q; { static char keep[64][160][4]; strcpy(keep[r][c], q.s); o->s = keep[r][c]; }
        if (at >= 0) { printf("\033[?25l"); at = -2; }          /* (the cursor doesn't run about with it) */
        if (pr != r || pc != c) printf("\033[%d;%dH", r + 1, c + 1);
        if (ul != q.ul || bl != q.bl) { printf("\033[0%s%sm", q.ul ? ";4" : "", q.bl ? ";5" : ""); ul = q.ul; bl = q.bl; fg = -1; }
        if (fg != q.fg || bg != q.bg) { colour(fg = q.fg, bg = q.bg); }
        printf("%s", q.s); pr = r; pc = c + 1;
    }
    {   /* the cursor: sent only when it changes, or the terminal never gets to show it */
        int a = (vr[14] << 8 | vr[15]) - (vr[12] << 8 | vr[13]), w = vr[1] + vr[27], to = w && a >= 0 && a < rows * w && (vr[10] >> 5 & 3) != 1 ? a : -1;
        if (to != at) { if (to >= 0) printf("\033[%d;%dH\033[?25h", a / w + 1, a % w + 1); else printf("\033[?25l"); at = to; }
    }
    fflush(stdout);
}
/* Terminals that show pictures: 1 iTerm2's way (WezTerm knows it), 2 kitty's (Ghostty too, and iTerm2 from 3.6: its own way
   counts as a download there, and it asks the user about each picture). One picture is the
   whole screen, with our own fonts, over 80 x 25 cells of the terminal, however large they are. (One for each row that
   changed did not work: iTerm2 3.7 showed the last one only.) */
static void howshown(const char *want) {
    const char *t = getenv("TERM_PROGRAM"), *l = getenv("LC_TERMINAL"), *k = getenv("TERM"); if (!t) t = ""; if (!l) l = ""; if (!k) k = "";
    if (want) { pictures = !strcmp(want, "iterm") ? 1 : !strcmp(want, "kitty") ? 2 : 0; return; }
    if (getenv("TMUX")) return;                             /* (it lets neither through) */
    if (!strcmp(t, "iTerm.app") || !strcmp(l, "iTerm2")) {
        const char *v = getenv("LC_TERMINAL_VERSION"); int a = 0, b = 0; if (!v) v = getenv("TERM_PROGRAM_VERSION");
        if (v && sscanf(v, "%d.%d", &a, &b) == 2 && a * 100 + b >= 306) pictures = 2;
    }
    else if (!strcmp(t, "WezTerm")) pictures = 1;
    else if (getenv("KITTY_WINDOW_ID") || !strcmp(k, "xterm-kitty") || !strcmp(t, "ghostty")) pictures = 2;
}
static void send64(const u8 *b, size_t n, int rows) {
    static int id = 12801;               /* two in turn: the new one is there before the old one goes */
    static const char d[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    char *o = malloc(n * 4 / 3 + 8), *q = o; size_t m;
    for (size_t i = 0; i < n; i += 3) { u32 v = b[i] << 16 | (i + 1 < n ? b[i + 1] << 8 : 0) | (i + 2 < n ? b[i + 2] : 0); *q++ = d[v >> 18]; *q++ = d[v >> 12 & 63]; *q++ = i + 1 < n ? d[v >> 6 & 63] : '='; *q++ = i + 2 < n ? d[v & 63] : '='; }
    m = q - o; printf("\033[H"); id ^= 1;
    if (pictures == 1) { printf("\033]1337;File=inline=1;size=%zu;width=80;height=%d;preserveAspectRatio=0;doNotMoveCursor=1:", n, rows); fwrite(o, 1, m, stdout); putchar(7); }
    else for (size_t i = 0; i < m; i += 4096) { size_t c = m - i < 4096 ? m - i : 4096;
        if (!i) printf("\033_Ga=T,f=100,i=%d,p=%d,c=80,r=%d,C=1,q=2,m=%d;", id, id, rows, c < m); else printf("\033_Gq=2,m=%d;", i + c < m);
        fwrite(o + i, 1, c, stdout); printf("\033\\"); }
    if (pictures == 2) printf("\033_Ga=d,d=I,i=%d,q=2\033\\", id ^ 1);
    free(o);
}
static void paintpictures(void) {
    static u8 old[512][1280], px[2560]; static int was = -1; int w = wide(), h = high(), k = w | h << 16, new = k != was;
    if (w > 1280 || w < 8 || h > 512 || !h) return;
    dark = (long)(now() / .27) & 1;
    if (new) { if (pictures == 2) printf("\033_Ga=d,q=2\033\\"); printf("\033[?25l\033[0;48;5;16m\033[2J"); was = k; }
    for (int y = 0; y < h; y++) { pixels(y, px); if (memcmp(px, old[y], w)) { memcpy(old[y], px, w); new = 1; } }
    if (!new) return;
    char *b = 0; size_t len = 0; FILE *f = open_memstream(&b, &len); pngto(f, 0, h, w < 640 ? 4 : 2, h > 300 ? 2 : 4); fclose(f);
    printf("\033[?2026h"); send64((u8 *)b, len, h > 208 ? 25 : (h + 7) / 8); printf("\033[?2026l"); fflush(stdout); free(b);    /* (shown at once, where the terminal knows this) */
}
/* What the mouse did here, one after the other: a tap's press and release come together, but the C128 must see the button down
   for some ticks, and only when the pointer has got there */
static struct { int x, y, b; } mq[256]; static int mqh, mqt; static u64 mqat; static double calm;
static void mousesaid(int x, int y, int b) {
    int l = mqh - 1; if (mqh - mqt > 1 && mq[l & 255].b == b && mq[(l - 1) & 255].b == b) { mq[l & 255].x = x; mq[l & 255].y = y; return; }    /* only on its way */
    if (mqh - mqt < 256) { mq[mqh & 255].x = x; mq[mqh & 255].y = y; mq[mqh++ & 255].b = b; }
}
static void mousegoes(void) {
    static int x = -1, y = -1;
    if (mqh == mqt || mtx >= 0 || cyc < mqat) return;
    if (mq[mqt & 255].x != x || mq[mqt & 255].y != y) { learn(); mtx = x = mq[mqt & 255].x; mty = y = mq[mqt & 255].y; mleft = 200; return; }
    holds = mq[mqt & 255].b >> 2;
    if ((mq[mqt & 255].b & 3) != buttons) { buttons = mq[mqt & 255].b & 3; mqat = cyc + SEC / 7; }
    mqt++;
}
/* Where the mouse is, in the C128's 320 x 200. A terminal says the cell; asked for it (mode 1016), many say the pixel, but some
   count points and some the screen's finer pixels. So: a cell first, then the mode, an answer that shows it is on (CSI 5 n), and
   the first place after it is compared with the last cell. FINE: 0 cells, 1 asked, 2 to compare, 3 pixels, 4 no use, 5 going back */
static int fine; static double finer;
static void mouseat(int c, int r, int *x, int *y) {
    static int lc, lr, lx, ly, tries; struct winsize z; double w = 0, h = 0;
    if (!ioctl(1, TIOCGWINSZ, &z) && z.ws_col && z.ws_row) { w = (double)z.ws_xpixel / z.ws_col; h = (double)z.ws_ypixel / z.ws_row; }
    if (fine == 2) {
        static const double by[] = { 1, 2, .5, 3 }; fine = 5;
        for (int i = 0; i < 4 && fine == 5; i++) { double a = c / ((lc - .5) * w * by[i]), b = r / ((lr - .5) * h * by[i]); if (a > .75 && a < 1.3 && b > .75 && b < 1.3) { fine = 3; finer = by[i]; } }
        if (fine == 5 && abs(c - lc) < 3 && abs(r - lr) < 3) fine = 4;          /* still cells: it does not know the mode */
        if (fine == 5) { printf("\033[?1016l\033[?1006h\033[5n"); fflush(stdout); }     /* it moved too far to tell: once more */
    }
    if (fine == 3) { lx = (c - 1) / (w * finer * 80) * 320; ly = (r - 1) / (h * finer * 25) * 200; }
    else if (fine != 5) {
        lc = c; lr = r; lx = (c - 1) * 4 + 1; ly = (r - 1) * 8 + 3;
        if (!fine && w >= 4 && h >= 6 && c >= 8 && r >= 4 && tries++ < 20) { fine = 1; printf("\033[?1016h\033[5n"); fflush(stdout); }
    }
    *x = lx; *y = ly;
}
static int keys(void) {                 /* 0: the end */
    static u8 b[4096]; static int n, held; struct timeval z = { 0, 0 }; fd_set s; int i = 0;
    FD_ZERO(&s); FD_SET(0, &s);
    if (select(1, &s, 0, 0, &z) > 0) { int k = read(0, b + n, sizeof b - n); if (k <= 0) return 0; n += k; } else if (!n) return 1; else if (n == 1 && b[0] == 27) { keyname("ESC"); n = 0; return 1; }
    while (i < n) {
        int k = b[i], a, c, r, m, x, y; char e;
        if (k == 28) return 0;
        if (k == 27 && i + 1 == n) break;                       /* the rest may come */
        if (k == 27 && b[i + 1] == '_' && (i + 2 == n || b[i + 2] == 'G')) {   /* the terminal's answer to a picture (iTerm2 gives one though told not to): not typed */
            int j = i + 2; while (j + 1 < n && !(b[j] == 27 && b[j + 1] == '\\')) j++;
            if (j + 1 >= n) { if (n - i > 200) i = n; break; }
            i = j + 2; continue;
        }
        if (k == 27 && b[i + 1] == '[' && b[i + 2] == '<') {    /* the mouse */
            b[n < 4095 ? n : 4095] = 0; m = 0;
            if (sscanf((char *)b + i + 3, "%d;%d;%d%c%n", &a, &c, &r, &e, &m) < 4) break;
            i += 3 + m;
            if (!(a & 96)) { int w = (a & 3) == 2 ? 2 : 1; if (e == 'M') { held |= w; calm = now() + .45; } else held &= ~w; }
            if (a & 64) continue;
            mouseat(c, r, &x, &y); if (x < 320 && y < 200) mousesaid(x, y, held | (a & 4));        /* 4: with SHIFT */
            continue;
        }
        if (k == 27 && (b[i + 1] == '[' || b[i + 1] == 'O')) {
            int j = i + 2, p = 0; while (j < n && (isdigit(b[j]) || b[j] == ';')) { if (b[j] != ';') p = p * 10 + b[j] - '0'; else p = 0; j++; }
            if (j >= n) break;
            if (b[j] == 'n') fine = fine == 1 ? 2 : fine == 5 ? 0 : fine;
            switch (b[j]) { case 'A': keyname("UP"); break; case 'B': keyname("DOWN"); break; case 'C': keyname("RIGHT"); break; case 'D': keyname("LEFT"); break; case 'H': keyname("HOME"); break; case 'Z': keyname("SHIFT-TAB"); break;
            case 'P': case 'Q': case 'R': case 'S': { char t[3] = { 'F', b[j] - 'P' + '1', 0 }; keyname(t); } break;
            case '~': if (p == 15) keyname("F5"); else if (p > 16 && p < 20) { char t[3] = { 'F', p - 17 + '6', 0 }; keyname(t); } else if (p == 21) return 0; else if (p == 3) presschar(127); else if (p == 2) keyname("HELP"); break; }
            i = j + 1; continue;
        }
        if (k == 27) { char t[4] = { 'C', '=', b[i + 1], 0 }; if (b[i + 1] == 27) { keyname("ESC"); i++; } else { keyname(t); i += 2; } continue; }  /* Alt is C= */
        presschar(k == 127 ? 8 : k); i++;
    }
    memmove(b, b + i, n - i); n -= i; return 1;
}
static void live(double speed) {
    struct termios t; double t0 = now(), next = 0; u64 c0 = cyc;
    if (!isatty(0) || tcgetattr(0, &tio)) { fprintf(stderr, "cpm128: no terminal here; -s SCRIPT?\n"); exit(2); }
    t = tio; cfmakeraw(&t); tcsetattr(0, TCSANOW, &t); raw = 1; atexit(untty);
    printf("\033[?1049h\033[?1003h\033[?1006h\033]0;CP/M - F10 or Ctrl-\\ ends\007");
    while (keys() && !ended) {
        double w = now();
        if (speed <= 0) {       /* as fast as it goes while a program works; a program that only waits for a key gets the C128's
                                   time, or its clock would race, and this computer would be busy with waiting */
            /* (after a press as well: the time between two clicks is the hand's) */
            static double due; u64 q; long p; int idle;
            if (constpc < 0) learn();
            do { q = vtouched + dtouched; p = polls; mousegoes(); run(cyc + SEC / 25); idle = (mtx < 0 && w < calm) || typed() && mtx < 0 && polls > p + 2 && vtouched + dtouched == q; } while ((!idle || (mqh != mqt && w >= calm)) && !ended && now() < w + .02);
            if (now() >= next) { pictures ? paintpictures() : paint(); next = now() + .033; }
            if (!idle) due = 0;
            else { if (due < w - .1) due = w; due += .02; w = now(); if (due > w) usleep((due - w) * 1e6); }
            continue;
        }
        u64 goal = c0 + (u64)((w - t0) * 2 * SEC * speed);
        if (goal > cyc + SEC) { c0 = cyc; t0 = w; goal = cyc + SEC / 10; }
        mousegoes(); run(goal);
        if (now() >= next) { pictures ? paintpictures() : paint(); next = now() + .033; }
        usleep(8000);
    }
    untty();
}

int main(int argc, char **argv) {
    const char *rom = 0, *scr = 0, *show = 0, *im[4]; int n = 0, stats = 0, top = 0; double speed = 0, t0 = now();
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-s") && i + 1 < argc) scr = argv[++i];
        else if (!strcmp(argv[i], "-w")) saving = 1;
        else if (!strcmp(argv[i], "-ntsc")) { SEC = 1022727; HZ = 60; }
        else if (!strcmp(argv[i], "-reu") && i + 1 < argc) reusize = atoi(argv[++i]) << 10;
        else if (!strcmp(argv[i], "-reufile") && i + 1 < argc) reufile = argv[++i];
        else if (!strcmp(argv[i], "-chargen") && i + 1 < argc) rom = argv[++i];
        else if (!strcmp(argv[i], "-print") && i + 1 < argc) { if (!(printer = fopen(argv[++i], "wb"))) { perror(argv[i]); return 2; } }
        else if (!strcmp(argv[i], "-speed") && i + 1 < argc) speed = atof(argv[++i]);
        else if (!strcmp(argv[i], "-show") && i + 1 < argc) show = argv[++i];
        else if (!strcmp(argv[i], "-stats")) stats = 1;
        else if (!strcmp(argv[i], "-profile")) top = 1;
        else if (!strcmp(argv[i], "-answers")) answers = 1;
        else if (argv[i][0] != '-' && n < 4) im[n++] = argv[i];
        else { n = 0; break; }
    }
    if (!n) { fprintf(stderr, "usage: cpm128 [-s SCRIPT] [-w (changes go to the images)] [-reu K (0: none)] [-reufile FILE] [-speed N (1: a C128's)]\n"
        "              [-print FILE] [-chargen FILE] [-show text|iterm|kitty] [-ntsc] [-stats] [-profile] [-answers] IMAGE [IMAGE for drive 9 ...]\n"); return 2; }
    for (int i = 0; i < n; i++) if (!insert(8 + i, im[i])) return 2;
    if (reusize) reu = calloc(1, reusize);
    if (reu && reufile) {
        FILE *h = fopen(reufile, "rb");
        if (h) { if (fread(reu, 1, reusize, h) != reusize) fprintf(stderr, "%s: shorter than the REU (-reu K)\n", reufile); fclose(h); }
        if (saving) atexit(reukeep);
    }
    if (top) prof = calloc(1 << 17, sizeof *prof);
    boot(rom);
    if (scr) { FILE *f = strcmp(scr, "-") ? fopen(scr, "r") : stdin; if (!f) { perror(scr); return 2; } sname = scr; n = script(f); }
    else { nopointer = 1; howshown(show); live(speed); n = 0; }
    savedisks(); if (printer) fclose(printer);
    if (stats) { double s = now() - t0; fprintf(stderr, "%.2f s here for %.1f s there, %.0f million instructions a second; disk reads %ld, writes %ld; at the Z80's ROM %ld, unknown ports %ld\n", s, cyc / 2. / SEC, steps / s / 1e6, ncmd[2], ncmd[3], badrom, unknown); }
    if (top) for (int k = 0; k < 30; k++) { int b = 0; for (int i = 1; i < 1 << 17; i++) if (prof[i] > prof[b]) b = i; if (!prof[b]) break; fprintf(stderr, "%d:%04X %5.1f%%\n", b >> 16, b & 65535, prof[b] * 100. / steps); prof[b] = 0; }
    return n;
}
