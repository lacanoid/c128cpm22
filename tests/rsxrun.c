/* rsxrun.c - CBM.COM's RSX (src/test/cpm/cbmrsx.z80) on the host
 *
 *   rsxrun CBM.COM IMAGE DRIVE TEXT COMMAND...      (tests/test_cbmrsx.py)
 *
 * DRIVE: 1541 (no burst), 1571, 1581. Loads the RSX as CP/M 3 does, with a
 * stand-in for the BDOS (49, 60, 105, 2) and for BIOS8502's commands 2, 3,
 * 5 and 6, which checks what the RSX tells it about a sector. Commands:
 *   dir PATTERN    dirx PATTERN (all extents)   dira X (drive ?: all)   size NAME   free
 *   type NAME (sequential; to stdout)   multi NAME N (N records a call)
 *   rand NAME REC...    two NAME NAME (both at once, by turns)
 *   err NAME (write to it, error mode FFh)    swap IMAGE    cur NAME
 *   put NAME FILE N (make, N records a call, close)   lost NAME FILE (no close, warm boot)
 *   puts NAME FILE NAME FILE (both at once)   poke NAME SEED REC... (function 34)
 *   app NAME FILE    del NAME    ren OLD NEW    attr NAME 0/1    save IMAGE    ro    wp
 */
#define main z80run_main
#include "z80run.c"
#undef main
enum { SCBA = 0xF000, NEXTB = 0xE000, FC = 0x200, DMA = 0x1000 };
static u8 img[1000000]; static long ilen; static int drive, sec = 0, reads, writes, fresh = 1, err = 1, wp, stale; static u16 base;
static void load(const char *n) { FILE *h = fopen(n, "rb"); if (!h) die("image"); ilen = fread(img, 1, sizeof img, h); fclose(h); }
static int spt(int t) { if (ilen > 400000) return t >= 1 && t <= 80 ? 40 : 0; if (t > 35 && ilen > 200000) t -= 35; return t < 1 || t > 35 ? 0 : t < 18 ? 21 : t < 25 ? 19 : t < 31 ? 18 : 17; }
static void drive85(void) {
    u8 *m = M + 0xFD09; int t = m[1], s = m[2]; long o = 0;
    M[0xFD08] = r[7];
    if (m[0] != 9) die("device");
    if (M[0xFD08] == 6) { if (m[1] != 15 || m[2] != 2 || memcmp(M + 0xFF10, "I0", 2)) die("DOS command"); stale = 0; return; }
    if (M[0xFD08] != 2 && M[0xFD08] != 3 && M[0xFD08] != 5) die("command");
    if (M[0xFD08] == 5) { m[3] = err || drive == 1541 ? 0xFF : drive == 1581 ? 0x20 : 0; m[4] = drive != 1541 && !fresh; fresh = err = 0; return; }
    if (m[9] > 1) die("address");
    m[3] = 1; if (s >= spt(t)) { err = 1; return; }
    if (drive == 1541) { if (m[4] != 0xFF || m[6]) die("burst bits"); }
    else {
        if (m[5] != t || m[6] && m[6] != spt(t)) die("track");
        if (drive == 1581 ? m[4] != 0x80 || m[7] != s : m[4] != (t > 35 ? 16 : 0) || m[7] * 5 % spt(t) != s) die("position");
    }
    for (int i = 1; i < t; i++) o += spt(i);
    if (M[0xFD08] == 3) {
        if (wp) { err = 1; return; }
        if (ilen > 400000 ? t == 40 && s < 3 : (t == 18 || t == 53) && !s) stale = 1;
        memcpy(img + (o + s) * 256, M + 0xFE00, 256); m[3] = 0; writes++; return;
    }
    memcpy(M + 0xFE00, img + (o + s) * 256, 256); m[3] = 0; reads++;
}
static u16 call(int f, u16 de) {
    r[1] = f; r[2] = de >> 8; r[3] = de; SP = 0xDF00; push(0xDFF0); PC = base + 6; cyc = 0;
    for (;;) {
        if (cyc > 3000000000ull) die("too long");
        if (PC == 0xDFF0) { if (r[7] != r[5] || r[0] != r[4]) die("A,B are not L,H"); if (SP != 0xDF00) die("stack"); if (M[0x350 - 16] != 0x77) die("CURDRV"); return HL; }
        if (PC == 0) { puts("WARM BOOT"); exit(0); }
        if (PC == 0xFD20) { drive85(); memset(r, 0x5A, 8); PC = pop(); continue; }
        if (PC == NEXTB) {
            u16 v = 0;
            switch (r[1]) {
            case 2: putchar(r[3]); break;
            case 49: v = M[DE] == 0x3A ? SCBA : rw(SCBA + M[DE]); break;
            case 60: case 98: break;
            case 14: M[SCBA + 0x3E] = r[3]; break;
            case 25: v = M[SCBA + 0x3E]; break;
            case 50: if (M[DE] != 9 || M[DE + 4]) die("BIOS call"); M[0x350 - 16] = M[DE + 2]; fresh = 1; fprintf(stderr, "login %d\n", M[DE + 2]); break;
            case 105: v = sec; break;
            case 24: v = 1; break;
            default: printf("BDOS %d\n", r[1]);
            }
            s16(2, v); r[7] = v; r[0] = v >> 8; PC = pop(); continue;
        }
        step();
    }
}
static u16 mkfcb(u16 f, const char *n, int dr) {
    memset(M + f, 0, 36); M[f] = dr; memset(M + f + 1, ' ', 11);
    for (int i = 1; *n; n++) if (*n == '.') i = 9; else if (*n == '*') { int e = i < 9 ? 9 : 12; while (i < e) M[f + i++] = '?'; } else M[f + i++] = *n;
    return f;
}
static u8 fb[4][1000000]; static int fl[4];
static int file(int k, const char *n) { FILE *h = fopen(n, "rb"); if (!h) die("file"); int l = fread(fb[k], 1, sizeof fb[k] - 128, h); fclose(h); memset(fb[k] + l, 0x1A, 128); return fl[k] = (l + 127) / 128; }
static int wrec(int f, u16 fcb, const u8 *p, int n) { memcpy(M + DMA, p, 128 * n); M[SCBA + 0x4A] = n; u16 v = call(f, fcb); M[SCBA + 0x4A] = 1; if (v & 255) { printf("WRITE %04X\n", v); return 1; } return 0; }
static void open_(u16 f, const char *n, int dr) { if (call(15, mkfcb(f, n, dr)) == 0xFF) { printf("NO FILE %s\n", n); exit(1); } }
int main(int c, char **v) {
    FILE *h; int i, n, n2, a; static u8 com[65536]; u16 o, w, p;
    if (c < 6 || !(h = fopen(v[1], "rb"))) return 2;
    fread(com, 1, sizeof com, h); fclose(h);
    load(v[2]); drive = atoi(v[3]);
    o = com[16] | com[17] << 8; w = com[18] | com[19] << 8; base = (0xD000 - w) & 0xFF00;
    if (com[0] != 0xC9 || com[15] != 1) die("header");
    for (i = 0; i < w; i++) M[base + i] = com[o + i] + (com[o + w + i / 8] >> (7 - i % 8) & 1 ? (base >> 8) - 1 : 0);
    ww(base + 10, NEXTB); M[0x350 - 16] = 0x77; M[SCBA + 0x4A] = 1; ww(SCBA + 0x3C, DMA); M[SCBA + 0x44] = 3;
    memcpy(M + 0x300, "\xC8\2KD\0", 6); call(60, 0x300);
    if (rw(0x304) != base) die("call 60");
    M[base + 0x1B] = 1; M[base + 0x1D] = 9; M[base + 0x1E] = atoi(v[4]); ww(base + 0x1F, 0x350); M[0x350] = getenv("AT") ? 9 : 8; M[0x351] = getenv("BT") ? 9 : 10;
    for (a = 5; a < c; a++) {
        const char *q = v[a];
        if (!strncmp(q, "dir", 3)) {
            p = mkfcb(FC, v[++a], 11); if (q[3] == 'x') M[p + 12] = M[p + 14] = '?'; if (q[3] == 'a') { call(14, 10); *(M + p) = '?'; }
            for (n = call(17, p); n != 0xFF; n = call(18, p)) {
                if (n || (M[DMA] != 3 && M[DMA] != 13 && M[DMA]) || M[DMA + 32] != 0xE5) die("entry");
                for (n2 = i = 0; i < 8; i++) n2 += rw(DMA + 16 + 2 * i) != 0;
                printf(M[DMA] == 13 ? "%.11s %d %d %d T\n" : "%.11s %d %d %d\n", M + DMA + 1, M[DMA + 12] + 32 * M[DMA + 14], M[DMA + 15], n2);
            }
        } else if (!strcmp(q, "type") || !strcmp(q, "multi")) {
            open_(FC, v[++a], 11); if (*q == 'm') M[SCBA + 0x4A] = atoi(v[++a]);
            for (;;) { w = call(20, FC); n = w & 255 ? w >> 8 : M[SCBA + 0x4A]; if ((w & 255) > 1) die("read"); fwrite(M + DMA, 1, 128 * n, stdout); if (w & 255) break; }
            M[SCBA + 0x4A] = 1;
        } else if (!strcmp(q, "rand")) {
            for (open_(FC, v[++a], 11); a + 1 < c; ) {
                ww(FC + 33, atoi(v[++a])); w = call(33, FC); putchar('0' + (w & 255)); if (!w) fwrite(M + DMA, 1, 128, stdout);
                call(36, FC); if (rw(FC + 33) != atoi(v[a])) die("position");
            }
        } else if (!strcmp(q, "two")) {
            open_(FC, v[++a], 11); open_(FC + 64, v[++a], 11);
            for (n = 0; n < 2; ) for (n = i = 0; i < 2; i++) if (call(20, FC + 64 * i)) n++; else fwrite(M + DMA, 1, 128, stdout);
        } else if (!strcmp(q, "size")) { if (call(35, mkfcb(FC, v[++a], 11))) puts("NONE"); else printf("%d\n", rw(FC + 33)); }
        else if (!strcmp(q, "free")) { call(46, 10); printf("%d\n", rw(DMA)); }
        else if (!strcmp(q, "err")) { M[SCBA + 0x4B] = 0xFF; open_(FC, v[++a], 11); printf("%04X\n", call(21, FC)); M[SCBA + 0x4B] = 0; }
        else if (!strcmp(q, "put") || !strcmp(q, "lost")) {
            const char *n = v[++a]; int l = file(0, v[++a]), m = *q == 'p' ? atoi(v[++a]) : 1;
            if ((w = call(22, mkfcb(FC, n, 11)))) { printf("MAKE %04X\n", w); continue; }
            for (i = 0; i < l; i += m) if (wrec(21, FC, fb[0] + 128 * i, l - i < m ? l - i : m)) break;
            if (*q == 'l') call(98, 0);
            if ((w = call(16, FC))) printf("CLOSE %04X\n", w);
        } else if (!strcmp(q, "puts")) {
            for (i = 0; i < 2; i++) { if (call(22, mkfcb(FC + 64 * i, v[a + 1], 11))) die("make"); file(i, v[a + 2]); a += 2; }
            for (i = 0; i < fl[0] || i < fl[1]; i++) for (n = 0; n < 2; n++) if (i < fl[n] && wrec(21, FC + 64 * n, fb[n] + 128 * i, 1)) die("full");
            if (call(16, FC) || call(16, FC + 64)) die("close");
        } else if (!strcmp(q, "poke")) {
            open_(FC, v[++a], 11); n = atoi(v[++a]);
            for (; a + 1 < c && v[a + 1][0] <= '9'; ) { u8 b[128]; i = atoi(v[++a]); memset(b, n + i, 128); ww(FC + 33, i); M[FC + 35] = 0; if (wrec(34, FC, b, 1)) break; }
            if ((w = call(16, FC))) printf("CLOSE %04X\n", w);
        } else if (!strcmp(q, "app")) {
            open_(FC, v[++a], 11); int l = file(0, v[++a]); while (!call(20, FC)) ;
            for (i = 0; i < l; i++) if (wrec(21, FC, fb[0] + 128 * i, 1)) break;
            if ((w = call(16, FC))) printf("CLOSE %04X\n", w);
        } else if (!strcmp(q, "del")) printf("%04X\n", call(19, mkfcb(FC, v[++a], 11)));
        else if (!strcmp(q, "trash")) printf("%04X\n", call(96, mkfcb(FC, v[++a], 11)));
        else if (!strcmp(q, "user")) M[SCBA + 0x44] = atoi(v[++a]);
        else if (!strcmp(q, "ren")) { mkfcb(FC + 64, v[a + 2], 0); mkfcb(FC, v[a + 1], 11); memcpy(M + FC + 16, M + FC + 64, 16); a += 2; printf("%04X\n", call(23, FC)); }
        else if (!strcmp(q, "attr")) { mkfcb(FC, v[++a], 11); if (atoi(v[++a])) M[FC + 9] |= 128; printf("%04X\n", call(30, FC)); }
        else if (!strcmp(q, "save")) { if (stale) die("the DOS has the old map"); h = fopen(v[++a], "wb"); fwrite(img, 1, ilen, h); fclose(h); }
        else if (!strcmp(q, "wrote")) {
            if (call(22, mkfcb(FC, v[++a], 11))) die("make");
            file(0, v[++a]); wrec(21, FC, fb[0], 1); load(v[++a]); fresh = 1; sec++;
            if ((w = call(16, FC))) printf("CLOSE %04X\n", w);
        } else if (!strcmp(q, "ro")) M[base + 0x22] = 1;
        else if (!strcmp(q, "wp")) wp = 1;
        else if (!strcmp(q, "swap")) { load(v[++a]); fresh = 1; sec++; }
        else if (!strcmp(q, "cur")) { call(15, mkfcb(FC, "X", 0)); call(14, 10); printf("%d %X\n", call(25, 0), call(24, 0)); open_(FC, v[++a], 0); call(20, FC); fwrite(M + DMA, 1, 128, stdout); call(14, 0); call(15, mkfcb(FC, "X", 0)); }
        else die("what?");
    }
    fprintf(stderr, "%d %d\n", reads, writes);
    return 0;
}
