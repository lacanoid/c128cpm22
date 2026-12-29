/* bdosrun.c - a CP/M program on a real BDOS, on the host (tests/test_bdos.py)
 *
 *   bdosrun BDOS.BIN PROG.COM "TAIL"        TR=1: trace the BDOS calls
 *
 * BDOS.BIN runs at DA00 on z80run.c's Z80, with a BIOS (E800) of two RAM
 * disks: 26 sectors a track, 2 system tracks, 1K blocks. A: starts with X
 * (5 records) and BIG (200 records, two extents) in user 1 and Y.TXT (3) in
 * user 0. ADD="2:TE.COM=path;14:..." puts files of the host there too; USER_=n: the user
 * area at the start. At the end: the console's text, then a line for each file on A:,
 * "user NAME.TYP records sum".
 *
 * CCP=path KEYS="DIR^MB:^M": no program, but the CCP itself, at D200, with these keys (^M: RETURN); it is read again at each
 * warm boot, as the BIOS does. The end is when it wants another key. (PROG.COM, "TAIL": "-")
 */
#define main z80run_main
#include "z80run.c"
#undef main
static u8 D[2][77][128 * 26];
static int nent;
static u8 *sec(int blk, int i) { int s = blk * 8 + i; return D[0][2 + s / 26] + s % 26 * 128; }
static void put(int user, const char *n, int blk, int recs) {
    for (int ex = 0, r0 = 0; r0 < recs; ex++, r0 += 128) {
        u8 *p = sec(0, nent / 4) + nent % 4 * 32; int k = recs - r0 > 128 ? 128 : recs - r0; nent++;
        memset(p, 0, 32); p[0] = user; memcpy(p + 1, n, 11); p[12] = ex; p[15] = k;
        for (int i = 0; i < k; i++) { p[16 + i / 8] = blk + (r0 + i) / 8; memset(sec(blk + (r0 + i) / 8, i % 8), 'A' + (r0 + i) % 23, 128); }
    }
}
static void add(char *l) {
    static int blk = 40; char *e;
    for (e = strtok(l, ";"); e; e = strtok(0, ";")) {
        char n[12] = "           ", *p = strchr(e, ':') + 1, *q = strchr(p, '='); int k = 0, u = atoi(e); long z; FILE *h = fopen(q + 1, "rb");
        for (; p < q; p++) if (*p == '.') k = 8; else n[k++] = *p;
        if (!h) die(q + 1);
        fseek(h, 0, 2); z = (ftell(h) + 127) / 128; rewind(h);
        put(u, n, blk, z);
        for (int i = 0; i < z; i++) { u8 *s = sec(blk + i / 8, i % 8); memset(s, 26, 128); fread(s, 1, 128, h); }
        blk += (z + 7) / 8; fclose(h);
    }
}
static void list(void) {
    for (int e = 0; e < 64; e++) {
        u8 *p = sec(0, e / 4) + e % 4 * 32; int n = 0; unsigned sum = 0;
        if (p[0] == 0xE5 || p[12]) continue;
        for (int ex = 0; ex < 8; ex++) for (int g = 0; g < 64; g++) {
            u8 *q = sec(0, g / 4) + g % 4 * 32;
            if (q[0] != p[0] || memcmp(q + 1, p + 1, 11) || q[12] != ex) continue;
            for (int i = 0; i < q[15]; i++, n++) for (int b = 0; b < 128; b++) sum = sum * 31 + sec(q[16 + i / 8], i % 8)[b];
        }
        printf("%d %.8s.%.3s %d %08X\n", p[0], p + 1, p + 9, n, n ? sum : 0);
    }
}
int main(int c, char **v) {
    static const u8 dpb[15] = { 26, 0, 3, 7, 0, 242, 0, 63, 0, 0xC0, 0, 16, 0, 2, 0 };
    /* the disk reset, user 0, then the program with a stack and the DMA at 80 */
    static const u8 st[] = { 0x31, 0, 0xD9, 0x0E, 13, 0xCD, 5, 0, 0x1E, 0, 0x0E, 32, 0xCD, 5, 0, 0x21, 0, 0, 0xE5, 0xC3, 0, 1 };
    FILE *h; int d = 0, t = 0, s = 0, tr = getenv("TR") != 0, in = 0; u16 dma = 0x80, f = 0, ret = 0; char a[130];
    if (c != 4) return 2;
    memset(D, 0xE5, sizeof D);
    put(1, "X          ", 2, 5); put(0, "Y       TXT", 3, 3); put(1, "BIG        ", 4, 200);
    if (getenv("ADD")) add(strdup(getenv("ADD")));
    if (!(h = fopen(v[1], "rb"))) return 2;
    fread(M + 0xDA00, 1, 3584, h); fclose(h);
    const char *ccp = getenv("CCP"), *k = getenv("KEYS"); static u8 cb[2048];
    if (ccp) { if (!(h = fopen(ccp, "rb"))) return 2; fread(cb, 1, 2048, h); fclose(h); }
    else { if (!(h = fopen(v[2], "rb"))) return 2; fread(M + 0x100, 1, 0xC000, h); fclose(h); }
    memcpy(M + 0xF100, dpb, 15);
    for (int i = 0; i < 2; i++) { u16 p = 0xF000 + 16 * i; ww(p + 8, 0xF200); ww(p + 10, 0xF100); ww(p + 12, 0xF300 + 64 * i); ww(p + 14, 0xF400 + 64 * i); }
    M[0] = 0xC3; ww(1, 0xE803); M[5] = 0xC3; ww(6, 0xDA06);
    snprintf(a, sizeof a, " %s", v[3]); M[0x80] = strlen(a); strcpy((char *)M + 0x81, a); fcb(0x6C, fcb(0x5C, a)); M[0x7C] = 0;
    memcpy(M + 0xD000, st, sizeof st); if (getenv("USER_")) M[0xD009] = atoi(getenv("USER_")); PC = 0xD000;
    if (ccp) { M[4] = getenv("USER_") ? atoi(getenv("USER_")) << 4 : 0; PC = 0; }
    for (;;) {
        if (cyc > 2000000000ull) die("too long");
        if (tr && PC == 5 && r[1] >= 13) {
            f = DE; ret = rw(SP); in = 1; fprintf(stderr, "%2d %04X", r[1], f);
            if (r[1] >= 15 && r[1] <= 40 && r[1] != 25 && r[1] != 26 && r[1] != 32) for (int i = 0; i < 33; i++) fprintf(stderr, i == 1 || i == 12 || i == 16 || i == 32 ? " %02X" : "%02X", M[(u16)(f + i)]);
        }
        if (in && PC == ret) { fprintf(stderr, " -> %02X\n", r[7]); in = 0; }
        if ((PC == 0 || PC == 0xE803) && ccp) { memcpy(M + 0xD200, cb, 2048); dma = 0x80; r[1] = M[4]; SP = 0xD000; PC = 0xD203; continue; }
        if (PC == 0 || PC == 0xE803) { puts(""); list(); return 0; }
        if (PC >= 0xE800 && PC < 0xE833) {
            u16 bc = BC;
            switch ((PC - 0xE800) / 3) {
            case 2: r[7] = 0; break;
            case 3: if (!ccp) die("the program asks for a key"); if (!k || !*k) { puts(""); list(); return 0; }
                if (*k == '^') { k++; r[7] = *k & 31; } else r[7] = *k; k++; break;
            case 4: putchar(r[1] & 127); break;
            case 8: t = 0; break;
            case 9: if (r[1] > 1) s16(2, 0); else { d = r[1]; s16(2, 0xF000 + 16 * d); } break;
            case 10: t = bc; break;
            case 11: s = bc; break;
            case 12: dma = bc; break;
            case 13: memcpy(M + dma, D[d][t] + s * 128, 128); r[7] = 0; break;
            case 14: memcpy(D[d][t] + s * 128, M + dma, 128); r[7] = 0; break;
            case 16: s16(2, bc); break;
            }
            PC = pop(); continue;
        }
        step();
    }
}
