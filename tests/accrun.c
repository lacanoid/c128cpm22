/* accrun.c - a desk accessory's keys on the host (tests/test_calc.py)
 *
 *   accrun CALC.ACC < KEYS      each key, then the last text drawn at the
 *                               window's row 1 and row 2, a line a key
 *   accrun X.ACC DIR < KEYS     its files in DIR; at the end the screen: 25
 *                               lines, then their attributes (2 hex each)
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
        if (full && PC >= 0xBFC0 && PC < 0xBFEA) {
            int f = (PC - 0xBFC0) / 3, y = r[2], x = r[3];
            if (f == 11) ta = r[7];
            if (f == 12) tf = r[7];
            if (f == 6) F &= ~CF;
            if (f == 5) { sc[y][x] = r[7]; at[y][x] = ta; }
            if (f == 2 || f == 3) for (i = 0; i < r[0]; i++) for (j = 0; j < r[1]; j++) { sc[y + i][x + j] = f == 2 ? tf : ' '; at[y + i][x + j] = ta; }
            if (f == 4) { while (M[HL]) { sc[y][x] = M[HL]; at[y][x++] = ta; s16(2, HL + 1); } r[3] = x; s16(2, HL + 1); }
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
        if (PC >= 0xBFC0 && PC < 0xBFEA) {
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
