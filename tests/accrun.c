/* accrun.c - a desk accessory's keys on the host (tests/test_calc.py)
 *
 *   accrun CALC.ACC < KEYS      each key, then the last text drawn at the
 *                               window's row 1 and row 2, a line a key
 * The accessory runs at C000 on z80run.c's Z80; the calls of accapi.inc's
 * table are caught at BFC0.
 */
#define main z80run_main
#include "z80run.c"
#undef main
int main(int c, char **v) {
    char row[25][40]; FILE *h; int k, wrow = 0, sent = 0, sp;
    memset(row, 0, sizeof row);
    if (c != 2 || !(h = fopen(v[1], "rb"))) return 2;
    fread(M + 0xC000, 1, 0x1200, h); fclose(h);
    SP = 0xB000; push(0); sp = SP; PC = 0xC000;
    for (;;) {
        if (cyc > 100000000000ull) die("too long");
        if (PC == 0) return SP == sp + 2 ? 0 : 4;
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
