/* accrun.c - a desk accessory's keys on the host (tests/test_calc.py)
 *
 *   accrun CALC.ACC < KEYS      each key, then the last text drawn at the
 *                               window's row 1 and row 2, a line a key
 *   accrun X.ACC DIR < KEYS     its files in DIR; at the end the screen: 25
 *                               lines, then their attributes (2 hex each).
 *                               The clipboard is DIR/CLIPBRD; sounds played
 *                               and settings changed go to stderr
 * The accessory runs at C000 on z80run.c's Z80; the calls of accapi.inc's
 * table are caught at BFC0.
 */
#define main z80run_main
#include "z80run.c"
#undef main
int main(int c, char **v) {
    char row[25][40]; FILE *h; int k, wrow = 0, sent = 0, sp;
    memset(row, 0, sizeof row);
    static u8 sc[25][80], at[25][80]; u8 ta = 0, tf = ' '; int i, j, full = c == 3;
    if (full) { dir = v[2]; tty = 1; c = 2; memset(sc, ' ', sizeof sc); }
    if (c != 2 || !(h = fopen(v[1], "rb"))) return 2;
    fread(M + 0xC000, 1, 0x1200, h); fclose(h);
    SP = 0xB000; push(0); sp = SP; PC = 0xC000;
    for (;;) {
        if (cyc > 100000000000ull) die("too long");
        if (PC == 0) return SP == sp + 2 ? 0 : 4;
        if (M[PC] == 0xED && (M[PC + 1] & 0xC6) == 0x40) {            /* the VDC: IN A,(C), OUT (C),r */
            static u8 reg; static u16 va; int o = M[PC + 1]; u8 v;
            PC += 2;
            if (o == 0x78) { if (r[1]) { r[7] = va * 7 >> 1; va++; } else r[7] = 0x80; }
            else { v = r[o >> 3 & 7]; if (!r[1]) reg = v; else if (reg == 18) va = v << 8 | va & 255; else if (reg == 19) va = va & 0xFF00 | v; }
            continue;
        }
        if (PC == 5) { bdos(); PC = pop(); continue; }
        if (full && PC >= 0xBFC0 && PC < 0xBFF3) {
            int f = (PC - 0xBFC0) / 3, y = r[2], x = r[3];
            if (f == 11) ta = r[7];
            if (f == 12) tf = r[7];
            if (f == 6) F &= ~CF;
            if (f == 5) { sc[y][x] = r[7]; at[y][x] = ta; }
            if (f == 2 || f == 3) for (i = 0; i < r[0]; i++) for (j = 0; j < r[1]; j++) { sc[y + i][x + j] = f == 2 ? tf : ' '; at[y + i][x + j] = ta; }
            if (f == 4) { while (M[HL]) { sc[y][x] = M[HL]; at[y][x++] = ta; s16(2, HL + 1); } r[3] = x; s16(2, HL + 1); }
            if (f == 14 || f == 15) {
                static u8 clip[1789]; char p[500]; FILE *q; int n = r[0] << 8 | r[1];
                snprintf(p, sizeof p, "%s/CLIPBRD", v[2]);
                if (f == 14) { if ((q = fopen(p, "wb"))) { fwrite(M + HL, 1, n > 1788 ? 1788 : n, q); fclose(q); } }
                else {
                    k = 0;
                    if ((q = fopen(p, "rb"))) { k = fread(clip, 1, n > 1788 ? 1788 : n, q); fclose(q); }
                    memcpy(M + (r[2] << 8 | r[3]), clip, k); M[(r[2] << 8 | r[3]) + k] = 0;
                    s16(0, k); if (k) F &= ~ZF; else F |= ZF;
                }
            }
            if (f == 10) fprintf(stderr, "sound %d\n", r[3]);
            if (f == 16) {                      /* CONMODE */
                static u8 b0[65536]; int d = r[2] << 8 | r[3], n = r[0]; static int once;
                if (!once) { once = 1; for (i = 0; i < 48; i++) { b0[0xDC00 + i * 12] = i < 6 ? 255 : 3; if (i < 5) sprintf((char *)b0 + 0xDE94 + i * 8, "SOUND%d  ", i); }
                    memcpy(M + 0xF000, "\1\120\0\17\0\146\106\10\0\377", 10); M[0xF010] = 24; M[0xF011] = 3; }
                fprintf(stderr, "conmode %d %d\n", r[1], r[1] == 10 || r[1] == 9 ? r[3] : 0);
                if (r[1] == 0) { s16(2, 0xF000); s16(1, 0xF010); s16(0, 0); r[7] = 16; }
                else if (r[1] == 1) { for (i = 0; i < 18; i++) fprintf(stderr, "%d ", M[0xF000 + i]); fprintf(stderr, "\n"); }
                else if (r[1] == 7) { memcpy(b0 + d, M + HL, n); fprintf(stderr, "bank0 %04x %d\n", d, M[HL]); }
                else if (r[1] == 8) memcpy(M + d, b0 + HL, n);
                else r[7] = r[3] == 0x3F ? 0 : 0;
                PC = pop(); continue;
            }
            if (f == 8) {
                if ((k = getchar()) == EOF) {
                    k = 27;
                    if (!sent) for (i = 0; i < 25; i++) { fwrite(sc[i], 1, 80, stdout); putchar(10); }
                    if (!sent) for (i = 0; i < 25; i++) { for (j = 0; j < 80; j++) printf("%02x", at[i][j]); putchar(10); }
                    sent = 1;
                }
                r[7] = 1; r[1] = k;
            }
            IY = 0x5555;                /* (twin.z80 uses it) */
            PC = pop(); continue;
        }
        if (PC >= 0xBFC0 && PC < 0xBFF3) {
            int f = (PC - 0xBFC0) / 3;
            if (f == 6) { wrow = r[2]; F &= ~CF; }                    /* AVSAVE */
            if (f == 4) { snprintf(row[r[2]], 40, "%s", (char *)M + HL); } /* AVTEXT */
            if (f == 8) {                                             /* ATWEVT */
                if (sent) printf("%s|%s\n", row[wrow + 1], row[wrow + 2]);
                memset(row, 0, sizeof row); sent = 1;
                if ((k = getchar()) == EOF) k = 27, sent = 0;
                r[7] = 1; r[1] = k;
            }
            PC = pop(); continue;
        }
        step();
    }
}
