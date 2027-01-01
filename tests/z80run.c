/* z80run.c - run a CP/M .COM on the host, for tests (tests/test_vi.py)
 *
 *   z80run PROG.COM DIR KEYFILE [ARGS] [-c COLS] [-f RECORDS]
 *   z80run -t PROG.COM DIR [ARGS]
 *
 * -t: a teletype for DRI's own tools (RMAC, LINK, GENCPM: they build
 * CP/M 3 here): console output to stdout, no keys (a program that asks
 * for one stops the run), random access, the FCBs at 5C and 6C.
 *
 * A Z80 (documented instructions; anything else stops it), the BDOS file
 * calls VI uses on the files of DIR (upper-case names, whole records),
 * the BIOS's CONST/CONIN fed from KEYFILE, CONOUT into an 80x25 ADM-3A/
 * ADM-31 screen. When the program ends or the keys run out the screen is
 * printed, then "exit" or "keys" and the cursor. -f: the disk is full
 * after so many records written. CONST says "no key" when the KEYFILE's
 * next byte is to be typed after a redraw: always.
 * -n WEB: a WiC64 on the user port (tests/test_net.py): the files of WEB are
 * the web server's; a TCP connection sends the file TCPIN, then takes the
 * keys of KEYFILE (CONST says so from then on), what the program sends goes
 * to the file TCPOUT.
 * -m: our BIOS's CONMODE (docs/CONSOLE.md), for MODE and CONFIG (tests/test_mode.py): what a program asks of it, and
 * how it ended, goes to the file TRACE; bank 0 is read from the file BANK0, if there is one, and written to it.
 * BUILT=0: a system without lights, printer, RS-232, mouse and smooth scrolling. With -3 it is where CP/M 3 has it.
 */
#include <sys/wait.h>
#include <ctype.h>
#include <dirent.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
typedef uint8_t u8; typedef uint16_t u16;
static u8 M[65536 + 4]; static u8 r[8]; /* B C D E H L (HL) A */
static u8 F; static u16 SP, PC; static u16 alt[4];
static unsigned long long cyc;
enum { CF = 1, NF = 2, PF = 4, HF = 16, ZF = 64, SF = 128 };
#define BC (r[0] << 8 | r[1])
#define DE (r[2] << 8 | r[3])
#define HL (r[4] << 8 | r[5])
static void s16(int p, u16 v) { if (p == 3) SP = v; else { r[p * 2] = v >> 8; r[p * 2 + 1] = v; } }
static u16 g16(int p) { return p == 3 ? SP : r[p * 2] << 8 | r[p * 2 + 1]; }
/* RAM bank 0 (-v): what is below FC00 is exchanged; iff, ticks: a timer interrupt in mode 2, KINT in bank 1 */
static u8 B0[0xFC00]; static int bank = 1, banks, iff;
static void setbank(int n) { static u8 t[sizeof B0]; if (n == bank) return; memcpy(t, M, sizeof t); memcpy(M, B0, sizeof t); memcpy(B0, t, sizeof t); bank = n; }
static u16 rw(u16 a) { return M[a] | M[(u16)(a + 1)] << 8; }
static void ww(u16 a, u16 v) { M[a] = v; M[(u16)(a + 1)] = v >> 8; }
static u16 imm(void) { u16 v = rw(PC); PC += 2; return v; }
static void push(u16 v) { SP -= 2; ww(SP, v); }
static u16 pop(void) { u16 v = rw(SP); SP += 2; return v; }
static u8 rd(int i) { return i == 6 ? M[HL] : r[i]; }
static void wr(int i, u8 v) { if (i == 6) M[HL] = v; else r[i] = v; }
static int par(u8 v) { v ^= v >> 4; v ^= v >> 2; v ^= v >> 1; return v & 1 ? 0 : PF; }
static u8 sz(u8 v) { return (v & SF) | (v ? 0 : ZF); }
static void die(const char *s) {
    fprintf(stderr, "z80run: %s at %04X: %02X %02X %02X SP %04X HL %04X DE %04X BC %04X\n",
            s, PC, M[PC], M[(u16)(PC + 1)], M[(u16)(PC + 2)], SP, HL, DE, BC);
    exit(3);
}
static void alu(int op, u8 v) {
    u8 a = r[7]; int c = F & CF, t;
    switch (op) {
    case 0: c = 0; /* fall through */
    case 1: t = a + v + c; F = sz(t) | ((a ^ v ^ t) & HF) | ((~(a ^ v) & (a ^ t) & 0x80) ? PF : 0) | (t > 255); r[7] = t; break;
    case 2: case 7: c = 0; /* fall through */
    case 3: t = a - v - c; F = sz(t) | ((a ^ v ^ t) & HF) | (((a ^ v) & (a ^ t) & 0x80) ? PF : 0) | NF | (t < 0); if (op != 7) r[7] = t; break;
    case 4: r[7] &= v; F = sz(r[7]) | par(r[7]) | HF; break;
    case 5: r[7] ^= v; F = sz(r[7]) | par(r[7]); break;
    case 6: r[7] |= v; F = sz(r[7]) | par(r[7]); break;
    }
}
static int cond(int c) { static const u8 m[4] = { ZF, CF, PF, SF }; int b = (F & m[c >> 1]) != 0; return (c & 1) ? b : !b; }
static u8 rot(int op, u8 v) {
    int c = F & CF, o;
    switch (op) {
    case 0: o = v >> 7; v = v << 1 | o; break;
    case 1: o = v & 1; v = v >> 1 | o << 7; break;
    case 2: o = v >> 7; v = v << 1 | c; break;
    case 3: o = v & 1; v = v >> 1 | c << 7; break;
    case 4: o = v >> 7; v <<= 1; break;
    case 5: o = v & 1; v = (v >> 1) | (v & 0x80); break;
    case 7: o = v & 1; v >>= 1; break;
    default: die("SLL"); return 0;
    }
    F = sz(v) | par(v) | o; return v;
}
static void ddfd(u16 *); static void ioout(u16, u8); static u8 ioin(u16);
static u16 IX, IY;
static void step(void) {
    u8 op = M[PC++]; int x = op >> 6, y = op >> 3 & 7, z = op & 7, p = y >> 1, q = y & 1; u16 a, b; uint32_t t; u8 v;
    cyc += 7;
    if (x == 1) { if (op == 0x76) die("HALT"); wr(y, rd(z)); return; }
    if (x == 2) { alu(y, rd(z)); return; }
    if (x == 0) switch (z) {
    case 0:
        if (y == 0) return;
        if (y == 1) { a = alt[3]; alt[3] = r[7] << 8 | F; r[7] = a >> 8; F = a; return; }
        v = M[PC++];
        if (y == 2) { if (!--r[0]) return; } else if (y > 3 && !cond(y - 4)) return;
        PC += (int8_t)v; cyc += 5; return;
    case 1: if (!q) { a = imm(); s16(p, a); } else { a = HL; b = g16(p); t = a + b; F = (F & (SF | ZF | PF)) | (t >> 16) | (((a ^ b ^ t) >> 8) & HF); s16(2, t); } return;
    case 2:
        switch (y) {
        case 0: M[BC] = r[7]; break; case 1: r[7] = M[BC]; break;
        case 2: M[DE] = r[7]; break; case 3: r[7] = M[DE]; break;
        case 4: ww(imm(), HL); break; case 5: s16(2, rw(imm())); break;
        case 6: a = imm(); if (banks && (a == 0xFF01 || a == 0xFF02)) setbank(a - 0xFF01); else M[a] = r[7]; break; case 7: r[7] = M[imm()]; break;
        } cyc += 6; return;
    case 3: s16(p, g16(p) + (q ? -1 : 1)); return;
    case 4: v = rd(y) + 1; wr(y, v); F = (F & CF) | sz(v) | (v == 0x80 ? PF : 0) | ((v & 15) ? 0 : HF); return;
    case 5: v = rd(y) - 1; wr(y, v); F = (F & CF) | sz(v) | (v == 0x7F ? PF : 0) | NF | ((v & 15) == 15 ? HF : 0); return;
    case 6: v = M[PC++]; wr(y, v); return;
    case 7:
        if (y < 4) { v = F & (SF | ZF | PF); r[7] = rot(y, r[7]); F = v | (F & CF); }
        else if (y == 5) { r[7] = ~r[7]; F |= HF | NF; }
        else if (y == 6) F = (F & (SF | ZF | PF)) | CF;
        else if (y == 7) F = (F & (SF | ZF | PF)) | ((F & CF) ? HF : CF);
        else {
            u8 d = 0; int c = F & CF; v = r[7];
            if ((F & HF) || (v & 15) > 9) d = 6;
            if (c || v > 0x99) { d |= 0x60; c = CF; }
            r[7] = (F & NF) ? v - d : v + d;
            F = (F & NF) | sz(r[7]) | par(r[7]) | c | ((v ^ r[7]) & HF);
        }
        return;
    }
    switch (z) {
    case 0: if (cond(y)) PC = pop(); return;
    case 1:
        if (!q) { a = pop(); if (p == 3) { r[7] = a >> 8; F = a; } else s16(p, a); }
        else if (p == 0) PC = pop();
        else if (p == 1) { for (int i = 0; i < 3; i++) { a = g16(i); s16(i, alt[i]); alt[i] = a; } }
        else if (p == 2) PC = HL; else SP = HL;
        return;
    case 2: a = imm(); if (cond(y)) PC = a; return;
    case 3:
        if (y == 0) PC = imm();
        else if (y == 1) {
            op = M[PC++]; x = op >> 6; y = op >> 3 & 7; z = op & 7; v = rd(z);
            if (x == 0) wr(z, rot(y, v)); else if (x == 1) F = (F & CF) | HF | ((v >> y & 1) ? (y == 7 ? SF : 0) : ZF | PF);
            else wr(z, x == 2 ? v & ~(1 << y) : v | 1 << y);
        } else if (y == 4) { a = rw(SP); ww(SP, HL); s16(2, a); }
        else if (y == 5) { a = DE; s16(1, HL); s16(2, a); }
        else if (y < 4) die("IN/OUT");
        return;
    case 4: a = imm(); if (cond(y)) { push(PC); PC = a; } return;
    case 5:
        if (!q) { push(p == 3 ? r[7] << 8 | F : g16(p)); return; }
        if (p == 0) { a = imm(); push(PC); PC = a; return; }
        if (p != 2) { ddfd(p == 1 ? &IX : &IY); return; }
        op = M[PC++]; y = op >> 3 & 7; z = op & 7; p = y >> 1; q = y & 1;
        if ((op >> 6) == 1) {
            if (z == 2) { a = HL; b = g16(p); t = q ? a + b + (F & CF) : a - b - (F & CF);
                F = ((t >> 8) & SF) | ((u16)t ? 0 : ZF) | ((t >> 16) & 1) | (((a ^ b ^ t) >> 8) & HF) | (q ? 0 : NF)
                  | (((q ? ~(a ^ b) : (a ^ b)) & (a ^ t) & 0x8000) ? PF : 0); s16(2, t); return; }
            if (z == 3) { a = imm(); if (q) s16(p, rw(a)); else ww(a, g16(p)); return; }
            if (z == 4) { v = r[7]; r[7] = 0; alu(2, v); return; }
        }
        if (op >= 0xA0 && z < 2 && y >= 4) {
            int d = (y & 1) ? -1 : 1, rep = y >= 6;
            do {
                cyc += 14; v = M[HL];
                if (z == 0) { M[DE] = v; s16(1, DE + d); F &= ~(HF | NF); } else { int c = F & CF; u8 s = r[7]; alu(7, v); F = (F & ~CF) | c; r[7] = s; }
                s16(2, HL + d); s16(0, BC - 1);
                F = (F & ~PF) | (BC ? PF : 0);
            } while (rep && BC && !(z == 1 && (F & ZF)));
            return;
        }
        if (op >> 6 == 1 && z == 0) { v = ioin(BC); if (y != 6) r[y] = v; F = (F & CF) | sz(v) | par(v); return; }
        if (op >> 6 == 1 && z == 1) { ioout(BC, r[y]); return; }
        if (op == 0x5F) { r[7] = cyc >> 2 & 127; F = (F & CF) | sz(r[7]); return; }     /* LD A,R: about right, and the same each time */
        PC -= 2; die("ED");
        return;
    case 6: alu(y, M[PC++]); return;
    case 7: die("RST");
    }
}
/* DD/FD: IX or IY for HL */
static void ddfd(u16 *ix) {
    u8 op = M[PC], v; int x = op >> 6, y = op >> 3 & 7, z = op & 7; u16 a, h;
    if (op == 0xCB) { a = *ix + (int8_t)M[PC + 1]; op = M[PC + 2]; PC += 3; x = op >> 6; y = op >> 3 & 7; v = M[a];
        if (x == 0) M[a] = rot(y, v); else if (x == 1) F = (F & CF) | HF | ((v >> y & 1) ? (y == 7 ? SF : 0) : ZF | PF);
        else M[a] = x == 2 ? v & ~(1 << y) : v | 1 << y; return; }
    if ((x == 1 && (y == 6 || z == 6)) || (x == 2 && z == 6) || op == 0x34 || op == 0x35 || op == 0x36) {
        a = *ix + (int8_t)M[PC + 1]; PC += 2;
        if (x == 1) { if (y == 6) M[a] = r[z]; else r[y] = M[a]; return; }
        if (x == 2) { alu(y, M[a]); return; }
        if (op == 0x36) { M[a] = M[PC++]; return; }
        v = M[a] + (op == 0x34 ? 1 : -1); M[a] = v; F = (F & CF) | sz(v) | (op == 0x35 ? NF | (v == 0x7F ? PF : 0) | ((v & 15) == 15 ? HF : 0) : (v == 0x80 ? PF : 0) | (v & 15 ? 0 : HF)); return; }
    h = HL; s16(2, *ix); step(); *ix = HL; s16(2, h);
}
/* -n: the WiC64. A request: header, data; the answer after PA2 goes low */
static const char *web; static u8 *wq, *wa; static size_t wqn, wan, wap; static int wflag, wpa2, wdummy, wtcp;
static long wtpos; static char werr[80] = "No error";
static void wanswer(int st, const void *d, size_t n) {
    int h = wq[0] == 'E' ? 5 : 3;
    wa = realloc(wa, n + 8); wa[0] = st; wa[1] = n; wa[2] = n >> 8; if (h == 5) { wa[3] = n >> 16; wa[4] = n >> 24; }
    memcpy(wa + h, d, n); wan = n + h; wap = 0;
}
static void wfail(int st, const char *s) { snprintf(werr, sizeof werr, "%s", s); wanswer(st, "", 0); }
static void wrun(const u8 *d, size_t n) {
    char p[600], s[400]; FILE *h; static u8 b[1 << 21]; size_t k; const char *q;
    snprintf(s, sizeof s, "%.*s", (int)n, d);
    switch (wq[1]) {
    case 0x00: wanswer(0, "2.1.0", 6); break;
    case 0x06: wanswer(0, "10.0.0.2", 9); break;
    case 0x10: wanswer(0, "net", 4); break;
    case 0x15: /* the file TIME: a line an answer, '!' first: an error */
        { static int tn; int i = 0; snprintf(p, sizeof p, "%s/TIME", web); snprintf(s, sizeof s, "12:00:00 27-12-2026");
          if ((h = fopen(p, "r"))) { while (i <= tn && fgets(s, sizeof s, h)) i++; tn++; fclose(h); s[strcspn(s, "\n")] = 0; }
          if (s[0] == '!') wfail(1, "Could not get local time"); else wanswer(0, s, strlen(s) + 1); break; }
    case 0x2D: if (n != 1 || !d[0]) die("timeout"); wanswer(0, "", 0); break;
    case 0x2A: for (k = 0; werr[k]; k++) p[k] = isupper((u8)werr[k]) ? werr[k] + 128 : islower((u8)werr[k]) ? werr[k] - 32 : werr[k]; p[k++] = 0; wanswer(0, p, k); break;
    case 0x01:
        if (!strcmp(web, "http")) {     /* -n http: really, with curl */
            char f[] = "/tmp/z80runXXXXXX"; int fd = mkstemp(f), st; snprintf(p, sizeof p, "%.*s", (int)n, d);
            if (!fork()) { execlp("curl", "curl", "-s", "-g", "-m", "60", "-o", f, p, (char *)0); _exit(9); }
            wait(&st); h = fdopen(fd, "rb"); k = fread(b, 1, sizeof b, h); fclose(h); remove(f);
            if (st) wfail(2, "no connection"); else wanswer(0, b, k); break;
        }
        q = strstr(s, "://"); if (!q) { wfail(2, "Malformed URL"); break; }
        q = strchr(q + 3, '/'); snprintf(p, sizeof p, "%s%s", web, q && q[1] ? q : "/index"); if (strchr(p, '?')) *strchr(p, '?') = 0;
        if (!(h = fopen(p, "rb"))) { wfail(5, "http response: 404"); break; }
        k = fread(b, 1, sizeof b, h); fclose(h); wanswer(0, b, k); break;
    case 0x21: snprintf(p, sizeof p, "%s/TCPOUT", web); if ((h = fopen(p, "wb"))) { fprintf(h, "%s\n", s); fclose(h); } wtcp = 1; wtpos = 0; wanswer(0, "", 0); break;
    case 0x22:
        snprintf(p, sizeof p, "%s/TCPIN", web); if (!wtcp || !(h = fopen(p, "rb"))) { wfail(4, "TCP connection closed"); break; }
        fseek(h, wtpos, SEEK_SET); k = fread(b, 1, 240, h); fclose(h); wtpos += k; if (!k) wtcp = 2; wanswer(0, b, k); break;
    case 0x23: snprintf(p, sizeof p, "%s/TCPOUT", web); h = fopen(p, "ab"); fwrite(d, 1, n, h); fclose(h); wanswer(0, "", 0); break;
    case 0x2E: wtcp = 0; wanswer(0, "", 0); break;
    default: die("WiC64 command");
    }
}
static u8 cia1[16]; /* its time of day, as set: the file TOD */
static int tstand; /* -s: it stands until its tenths are written. CLOCKRUNS: each reading of the tenths is one more, and the rest goes on with them */
static void tcarry(void) { static const u8 top[4] = { 0, 0x60, 0x60, 0 }; int i = 1; if (!getenv("CLOCKRUNS")) return;
    for (; i < 3; i++) { u8 *p = cia1 + 8 + i; *p += 1; if ((*p & 15) == 10) *p += 6; if (*p != top[i]) return; *p = 0; }
    u8 h = cia1[11] & 0x1F, pm = cia1[11] & 0x80; h = h == 9 ? 0x10 : h == 0x12 ? 1 : h + 1; if (h == 0x12) pm ^= 0x80; cia1[11] = h | pm; }
/* -v: the VDC (64K, colour), and keys asked for by CONST; what is shown at the
 * end is its screen: 25 rows, then their attributes. A key FF: "not yet" */
static int vdc; static u8 vr[256], VM[65536], vsel; static u16 vup(void) { return vr[18] << 8 | vr[19]; }
static void vset(u16 a) { vr[18] = a >> 8; vr[19] = a; }
static void vblock(int n) { u16 a = vup(), b = vr[32] << 8 | vr[33]; if (!n) n = 256; while (n--) VM[a++] = vr[24] & 128 ? VM[b++] : vr[31]; vset(a); vr[32] = b >> 8; vr[33] = b; }
/* KEYMAT="joystick,key,key;...": the C128's keyboard at CIA1 and D02F with port 2's joystick (1 up 2 down 4 left 8 right 16
 * button), keys numbered as kbd.z80's; an OUT to DFF0 goes on to the next group. HELD=key: only this one, all the time */
static const char *kmat; static u8 kjoy, kdown[11], kpa = 255, kext = 255;
static void knext(void) { kjoy = strtol(kmat, (char **)&kmat, 0); memset(kdown, 0, 11); while (*kmat == ',') { int k = strtol(kmat + 1, (char **)&kmat, 0); kdown[k >> 3] |= 1 << (k & 7); } if (*kmat == ';') kmat++; }
static u8 krows(void) { u8 r = 255; const char *h = getenv("HELD"); if (h) kdown[atoi(h) >> 3] |= 1 << (atoi(h) & 7); for (int c = 0; c < 11; c++) if (!((c < 8 ? kpa & ~kjoy : kext) >> (c & 7) & 1)) r &= ~kdown[c]; return r; }
static void ioout(u16 a, u8 v) {
    if (kmat && (a == 0xDC00 || a == 0xD02F || a == 0xDFF0)) { if (a == 0xDC00) kpa = v; else if (a == 0xD02F) kext = v; else knext(); return; }
    if (!web && (a == 0xDC00 || a == 0xD02F)) { if (a == 0xDC00) kpa = v; else kext = v; return; }
    if (vdc && a == 0xD600) { vsel = v; return; }
    if (vdc && a == 0xD601) { vr[vsel] = v; if (vsel == 31) { VM[vup()] = v; vset(vup() + 1); } if (vsel == 30) vblock(v); return; }
    if (web && a >> 4 == 0xDC0) {
        char p[600]; FILE *h; cia1[a & 15] = v; if (a == 0xDC08) tstand = 0; snprintf(p, sizeof p, "%s/TOD", web);
        if ((h = fopen(p, "wb"))) { fwrite(cia1 + 8, 1, 4, h); fclose(h); } return;
    }
    if (!web) die("OUT");
    if (a == 0xDD00) { int n = v >> 2 & 1; if (wpa2 && !n) { if (!wa) die("no request"); wflag = 1; wdummy = 1; } if (!wpa2 && n) wqn = 0; wpa2 = n; }
    else if (a == 0xDD01) {
        size_t hl, n; if (!wpa2) die("sending while receiving");
        wq = realloc(wq, wqn + 8); wq[wqn++] = v; wflag = 1;
        hl = wq[0] == 'E' ? 6 : 4; if (wqn < hl) return;
        n = wq[2] | wq[3] << 8; if (hl == 6) n |= wq[4] << 16 | (size_t)wq[5] << 24;
        if (wqn == hl + n) wrun(wq + hl, n); else if (wqn > hl + n) die("request too long");
    } else if (a != 0xDD02 && a != 0xDD03) die("OUT port");
}
static u8 ioin(u16 a);
static void run8502(u16 at);
static u8 ioin(u16 a) {
    u8 v = 0;
    if (kmat && a == 0xDC00) return kpa & ~kjoy;
    if ((kmat || !web) && a == 0xDC01) return krows();
    if (vdc && a == 0xD600) return 0x80;
    if (vdc && a == 0xD601) { if (vsel == 31) { v = VM[vup()]; vset(vup() + 1); return v; } return vr[vsel]; }
    if (a >> 4 == 0xDC0) { if (a == 0xDC08 && !tstand) { cia1[8] = (cia1[8] + 1) % 10; if (!cia1[8]) tcarry(); } return cia1[a & 15]; }
    if (!web) die("IN");
    if (a == 0xDD0D) { v = wflag ? 0x10 : 0; wflag = 0; }
    else if (a == 0xDD00) v = wpa2 << 2;
    else if (a == 0xDD01) { if (wdummy) wdummy = 0; else { if (wap >= wan) die("read past the answer"); v = wa[wap++]; } wflag = wap < wan; }
    else if (a != 0xDD02) die("IN port");
    return v;
}
/* the screen */
static char scr[25][81]; static int row, col, est, cols = 80, bells;
static void scroll(void) { memmove(scr[0], scr[1], 24 * 81); memset(scr[24], ' ', 80); }
static void out(u8 c) {
    static FILE *raw; if (getenv("RAW")) { if (!raw) raw = fopen(getenv("RAW"), "wb"); fputc(c, raw); fflush(raw); }
    if (est == 1) {
        est = 0;
        if (c == '=') est = 2;
        else if (c == 'T') memset(scr[row] + col, ' ', cols - col);
        else if (c == 'R') { memmove(scr[row], scr[row + 1], (24 - row) * 81); memset(scr[24], ' ', 80); }
        else if (c == 'E') { memmove(scr[row + 1], scr[row], (24 - row) * 81); memset(scr[row], ' ', 80); }
        else if (c == 'Y') { memset(scr[row] + col, ' ', cols - col); for (int i = row + 1; i < 25; i++) memset(scr[i], ' ', 80); }
        else if (c == 'G') est = 4;
        else if (c == 'Q') { memmove(scr[row] + col + 1, scr[row] + col, cols - col - 1); scr[row][col] = ' '; }
        else if (c == 'W') { memmove(scr[row] + col, scr[row] + col + 1, cols - col - 1); scr[row][cols - 1] = ' '; }
        else if (c == 'V' && vdc) est = 6;
        else if (c == 27) est = 5;
        else if (c != '(' && c != ')') die("escape sequence");
        return;
    }
    if (est == 2) { row = c - 32; est = 3; if (row < 0 || row > 24) die("row"); return; }
    if (est == 3) { col = c - 32; est = 0; if (col < 0 || col >= cols) die("column"); return; }
    if (est == 4) { est = 0; return; }
    if (est == 6) { est = 0; if (c == '1') { memset(VM + 0x4000, 0xF0, 8000); memset(VM + 0x8000, 0, 8000); } return; } /* low-res */
    if (est == 5) { est = c == 27 ? 4 : 0; return; }
    if (c == 27) est = 1;
    else if (c == 26) { memset(scr, ' ', sizeof scr); row = col = 0; }
    else if (c == 7) bells++;
    else if (c == 8) { if (col) col--; }
    else if (c == 11) { if (row) row--; }
    else if (c == 12) { if (col < cols - 1) col++; }
    else if (c == 13) col = 0;
    else if (c == 10) { if (row < 24) row++; else scroll(); }
    else if (c < 32) die("control code to the screen");
    else { scr[row][col++] = c; if (col == cols) { col = 0; if (row < 24) row++; else if (web) scroll(); else die("scrolled"); } }
}
/* the files */
static const char *dir; static long full = -1; static int tty;
static void fname(u16 f, char *o) {
    int n = sprintf(o, "%s/", dir), i;
    for (i = 1; i < 12; i++) { char c = M[f + i] & 127; if (i == 9 && c != ' ') o[n++] = '.'; if (c != ' ') o[n++] = c; }
    o[n] = 0;
}
static void ttybdos(void); static u8 nextkey(void);
static int cpm3;       /* -3: as CP/M 3; a chained command line goes to the file CHAIN */
/* disk drives for DUP: D8, D9 = image files, D8B = the disk the key 254 puts into drive 8 (and
   back). BIOS8502's commands 2, 3, 5, 6, 9 as src/boot/bios8502.s; an image of no known size is
   an unformatted disk, FMT = its size once it is formatted. DRAM: there is an M: */
static struct { char *n; u8 *d; long l; int fresh; } dk[3]; static int drives, busy;
static void dload(int i, const char *e) {
    char *n = getenv(e); if (!n) return;
    FILE *h = fopen(n, "rb"); if (!h) die("disk image");
    dk[i].n = n; dk[i].d = calloc(1, 900000); dk[i].l = fread(dk[i].d, 1, 900000, h); fclose(h); dk[i].fresh = 1; drives = 1;
}
static void dsave(void) { for (int i = 0; i < 3; i++) if (dk[i].n) { FILE *h = fopen(dk[i].n, "wb"); fwrite(dk[i].d, 1, dk[i].l, h); fclose(h); } }
static int dspt(long l, int t) { if (l > 400000) return t >= 1 && t <= 80 ? 40 : 0; if (t > 35 && l > 200000) t -= 35; return t < 1 || t > 35 ? 0 : t < 18 ? 21 : t < 25 ? 19 : t < 31 ? 18 : 17; }
static void b85(void) {
    u8 *m = M + 0xFD09, c = r[7]; int i = m[0] - 8, t = m[1], s = m[2]; long o = 0, l;
    busy = 1;
    if (i < 0 || i > 1 || !dk[i].d) { m[3] = c == 5 ? 0xFF : 1; return; }
    l = dk[i].l;
    if (c == 5) { m[3] = l < 100000 ? 0x0F : dk[i].fresh ? 0x0B : l > 400000 ? 0x20 : 0; dk[i].fresh = 0; return; }
    if (c == 6) {
        if (t != 15) die("not a DOS command");
        if (!memcmp(M + 0xFF10, "N0:", 3)) { l = dk[i].l = atol(getenv("FMT")); memset(dk[i].d, 0x4B, l); if (l > 400000) { u8 *h = dk[i].d + 39 * 10240; memset(h, 0, 10240); h[0] = 40; h[1] = 3; h[2] = 0x44; h[256] = 40; h[257] = 2; h[513] = 255; h[769] = 255; for (int k = 0; k < 80; k++) { u8 *e = h + 256 + k / 40 * 256 + 16 + k % 40 * 6; memset(e, 255, 6); e[0] = 40; if (k == 39) e[0] = 36, e[1] = 0xF0; } } else { u8 *h = dk[i].d + 17 * 21 * 256; memset(h, 0, 256); h[0] = 18; h[1] = 1; h[2] = 0x41; h[3] = 0x80; } }
        else if (memcmp(M + 0xFF10, "I0", 2) || s != 2) die("DOS command");
        m[3] = 0; return;
    }
    if (c == 9) { m[3] = 0; return; }
    if (c != 2 && c != 3) die("BIOS8502 command");
    if (m[9] != 1) die("address");
    m[3] = 1; if (s >= dspt(l, t)) return;
    if (m[5] != t || (m[6] && m[6] != dspt(l, t))) die("track");
    if (l > 400000 ? m[4] != 0x80 || m[7] != s : m[4] != (t > 35 ? 16 : 0) || m[7] * 5 % dspt(l, t) != s) die("position");
    for (int k = 1; k < t; k++) o += dspt(l, k);
    o = (o + s) * 256; m[3] = 0;
    if (getenv("BAD") && c == 2 && t == atoi(getenv("BAD")) && !s) { m[3] = 1; return; }
    if (c == 3) memcpy(dk[i].d + o, M + 0xFE00, 256); else memcpy(M + 0xFE00, dk[i].d + o, 256);
}
static u8 nextkey(void); static u8 keys[1 << 20]; static size_t nk, k_;
static u8 diskkey(void) {
    if (busy && keys[k_] != 3) { busy = 0; return 0; } /* a look at the keys in between: none but ^C */
    u8 k = nextkey();
    if (k == 254) { void *t = dk[0].n; u8 *d = dk[0].d; long l = dk[0].l; dk[0] = dk[2]; dk[2].n = t; dk[2].d = d; dk[2].l = l; dk[0].fresh = 1; k = nextkey(); }
    return k;
}
/* search with ?: the directory's names in order, one a call */
static int swild, sat;
static int scmp(const struct dirent **a, const struct dirent **b) { return strcmp((*a)->d_name, (*b)->d_name); }
static int snext(const char *d, u16 f, u16 dma) {
    struct dirent **l; int n = scandir(d, &l, 0, scmp), res = 255;
    for (int i = 0; i < n; i++) {
        char w[12]; const char *q = l[i]->d_name; int j = 0, ok = *q != '.';
        memset(w, ' ', 11); while (*q && *q != '.' && j < 8) w[j++] = *q++;
        if (*q == '.') { q++; for (j = 8; *q && j < 11;) w[j++] = *q++; }
        if (*q) ok = 0;
        for (j = 0; j < 11; j++) if (M[f + 1 + j] != '?' && (M[f + 1 + j] & 127) != (u8)w[j]) ok = 0;
        if (ok && i >= sat && res == 255) { sat = i + 1; M[dma] = 0; memcpy(M + dma + 1, w, 11); res = 0; }
        free(l[i]);
    }
    if (n >= 0) free(l);
    return res;
}
static void bdos(void) {
    if (tty) { ttybdos(); return; }
    char n[512], n2[512]; u16 f = DE; static u16 dma = 0x80; int res = 0; FILE *h; long pos;
    if (r[1] != 6) busy = 1;
    fname(f, n);
    switch (r[1]) {
    case 1: res = diskkey(); if (res >= 32) out(res); break;
    case 2: out(r[3]); break;
    case 5: { static FILE *lst; char p[600]; if (!lst) { snprintf(p, sizeof p, "%s/LST", dir); lst = fopen(p, "wb"); } if (lst) fputc(r[3], lst); break; }
    case 6: if (r[3] < 253) out(r[3]); else if (r[3] == 255) { if ((res = diskkey()) == 255) res = 0; } else die("BDOS 6"); break;
    case 9: while (M[f] != '$') out(M[f++]); break;
    case 10: res = nextkey(); for (pos = 0; res != 13; res = nextkey()) { M[f + 2 + pos++] = res; out(res); } M[f + 1] = pos; out(13); res = 0; break;
    case 11: break;
    case 12: res = cpm3 ? 0x31 : 0x22; break;
    case 104: case 105: if (!cpm3) die("CP/M 3's clock"); /* the date, hour, minute: the file SCBTIME */
        { static u8 scb[4]; if (r[1] == 105) { memcpy(M + f, scb, 4); M[f + 4] = 0; break; }
          memcpy(scb, M + f, 4); snprintf(n, sizeof n, "%s/SCBTIME", dir); h = fopen(n, "wb"); fwrite(scb, 1, 4, h); fclose(h); break; }
    case 49: { /* CP/M 3: a word of the system control block. The commands still waiting: the file WAITING, a | where the CCP is,
                  a CR after each command, put into a page of their own as the CCP does */
        u16 v = 0; char w[200], *at; if (!cpm3 || M[f + 1]) die("the SCB");
        snprintf(n, sizeof n, "%s/WAITING", dir); h = fopen(n, "rb");
        if (h) {
            w[fread(w, 1, sizeof w - 1, h)] = 0; fclose(h); at = strchr(w, '|'); if (!at) die("WAITING"); memmove(at, at + 1, strlen(at));
            strcpy((char *)M + 0xD819, w); v = M[f] == 0x11 ? 0xD800 : M[f] == 0x15 ? 0xD819 + (at - w) : 0;
        }
        r[7] = r[5] = v; r[4] = r[0] = v >> 8; return; }
    case 47: snprintf(n, sizeof n, "%s/CHAIN", dir); h = fopen(n, "wb"); if (!h) die("chain"); fwrite(M + dma, 1, strlen((char *)M + dma), h); fclose(h); break;
    case 13: case 14: case 25: case 29: case 32: break;
    case 18: res = swild ? snext(dir, f, dma) : 255; break;
    case 26: dma = f; break;
    case 15: res = access(n, F_OK) ? 255 : 0; break;
    case 16: res = 0; break;
    case 35: pos = 0; if ((h = fopen(n, "rb"))) { fseek(h, 0, SEEK_END); pos = (ftell(h) + 127) / 128; fclose(h); } else res = 255; M[f + 33] = pos; M[f + 34] = pos >> 8; M[f + 35] = 0; break;
    case 17: if ((swild = memchr(M + f + 1, '?', 11) != 0)) { sat = 0; res = snext(dir, f, dma); break; } res = access(n, F_OK) ? 255 : 0; if (!res) { M[dma] = 0; memcpy(M + dma + 1, M + f + 1, 11); if (access(n, W_OK)) M[dma + 9] |= 0x80; } break;
    case 19: res = remove(n) ? 255 : 0; if (drives) full = getenv("DRAM") ? atoi(getenv("DRAM")) : 0; break;
    case 22: h = fopen(n, "wb"); if (!h) die("make"); fclose(h); break;
    case 31: ww(0xF030, 64); r[7] = r[5] = 0x30; r[4] = r[0] = 0xF0; return;
    case 23: fname(f + 16, n2); res = rename(n, n2) ? 255 : 0; break;
    case 20: case 21:
        pos = (M[f + 12] * 128L + M[f + 32]) * 128;
        if (r[1] == 20) {
            h = fopen(n, "rb"); if (!h) die("read"); fseek(h, pos, SEEK_SET);
            memset(M + dma, 0x1A, 128); res = fread(M + dma, 1, 128, h) ? 0 : 1; fclose(h);
        } else if (full == 0) { res = 2; break; }
        else { if (full > 0) full--; h = fopen(n, "r+b"); if (!h) die("write"); fseek(h, pos, SEEK_SET); fwrite(M + dma, 1, 128, h); fclose(h); }
        if (++M[f + 32] == 128) { M[f + 32] = 0; M[f + 12]++; }
        break;
    case 33: case 34: case 40: /* one record, anywhere; CR and EX are left on it, as the BDOS does */
        pos = M[f + 33] | M[f + 34] << 8; M[f + 32] = pos & 127; M[f + 12] = pos >> 7;
        if (!(h = fopen(n, r[1] == 33 ? "rb" : "r+b"))) die("random");
        fseek(h, pos * 128, SEEK_SET);
        if (r[1] == 33) { memset(M + dma, 0x1A, 128); res = fread(M + dma, 1, 128, h) ? 0 : 1; } else fwrite(M + dma, 1, 128, h);
        fclose(h); break;
    case 36: pos = M[f + 12] * 128L + M[f + 32]; M[f + 33] = pos; M[f + 34] = pos >> 8; M[f + 35] = 0; break;
    default: die("BDOS call");
    }
    r[7] = r[5] = res; r[4] = r[0] = 0;
}
/* -t: the calls DRI's tools make. Function 20/21's position is S2, EX, CR */
static u16 tdma = 0x80;
static long recs(const char *n) { FILE *h = fopen(n, "rb"); long l; if (!h) return -1; fseek(h, 0, SEEK_END); l = ftell(h); fclose(h); return (l + 127) / 128; }
static int trw(const char *n, long rec, int wr) {
    FILE *h; int got;
    if (!wr) {
        if (!(h = fopen(n, "rb"))) return 9;
        fseek(h, rec * 128, SEEK_SET); memset(M + tdma, 0x1A, 128);
        got = fread(M + tdma, 1, 128, h); fclose(h); return got ? 0 : 1;
    }
    if (!(h = fopen(n, "r+b"))) return 9;
    fseek(h, rec * 128, SEEK_SET); fwrite(M + tdma, 1, 128, h); fclose(h); return 0;
}
static void ttybdos(void) {
    char n[512], n2[512]; u16 f = DE; int res = 0, fn = r[1]; FILE *h; long pos, l;
    fname(f, n);
    pos = ((M[f + 14] & 63) * 32L + (M[f + 12] & 31)) * 128 + M[f + 32];
    switch (fn) {
    case 0: exit(0);
    case 2: case 5: putchar(r[3] & 127); break;
    case 6: if (r[3] < 0xFD) putchar(r[3] & 127); break;
    case 9: while (M[f] != '$') putchar(M[f++] & 127); break;
    case 1: case 10: die("the program asks for a key");
    case 11: break;
    case 12: res = 0x22; break;
    case 13: case 14: case 25: case 32: break;
    case 16: res = access(n, F_OK) ? 255 : 0; break;
    case 26: tdma = f; break;
    case 15: case 17:
        l = recs(n); res = l < 0 ? 255 : 0;
        if (!res && fn == 15) { l -= pos - M[f + 32]; M[f + 15] = l > 128 ? 128 : l < 0 ? 0 : l; M[f + 14] = 0; }
        else if (!res) { memset(M + tdma, 0, 128); memcpy(M + tdma + 1, M + f + 1, 11); }
        break;
    case 18: res = 255; break;
    case 19: res = remove(n) ? 255 : 0; break;
    case 22: h = fopen(n, "wb"); if (!h) die("make"); fclose(h); M[f + 14] = 0; break;
    case 23: fname(f + 16, n2); res = rename(n, n2) ? 255 : 0; break;
    case 20: case 21:
        res = trw(n, pos, fn == 21); if (res) break;
        pos++; M[f + 32] = pos & 127; if (!M[f + 32]) M[f + 32] = 128;
        if (M[f + 32] == 128) { M[f + 32] = 0; if ((++M[f + 12] & 31) == 0) { M[f + 12] = 0; M[f + 14]++; } }
        break;
    case 33: case 34: case 40:
        pos = M[f + 33] | M[f + 34] << 8 | (long)M[f + 35] << 16;
        M[f + 32] = pos & 127; M[f + 12] = pos >> 7 & 31; M[f + 14] = pos >> 12;
        res = trw(n, pos, fn != 33); break;
    case 35: pos = recs(n); if (pos < 0) { res = 255; pos = 0; } /* fall through */
    case 36: M[f + 33] = pos; M[f + 34] = pos >> 8; M[f + 35] = pos >> 16; break;
    default: fprintf(stderr, "BDOS %d ", fn); die("BDOS call");
    }
    r[7] = r[5] = res; r[4] = r[0] = 0;
}
/* a word of the command line into the FCB at f, as the CCP does */
static const char *fcb(u16 f, const char *s) {
    int i;
    memset(M + f, 0, 16); memset(M + f + 1, ' ', 11);
    while (*s == ' ') s++;
    if (s[0] && s[1] == ':') { M[f] = toupper(*s) - 'A' + 1; s += 2; }
    for (i = 1; *s && !strchr(" .=,[", *s); s++) if (i < 9) M[f + i++] = toupper(*s);
    if (*s == '.') for (i = 9, s++; *s && !strchr(" .=,[", *s); s++) if (i < 12) M[f + i++] = toupper(*s);
    while (*s && *s != ' ') s++;
    return s;
}
static int mbios; static FILE *mtr; static u8 mrows, mview = 255, mpen;
static void mlog(const char *what, u16 a, int n) { fprintf(mtr, "%s", what); while (n--) fprintf(mtr, " %02X", M[a++]); fputc('\n', mtr); }
static void mstart(void) {
    char n[600]; FILE *h; static const u8 cst[] = { 0x3A, 0x9F, 0xFF, 0xFE, 5, 0xCC, 0, 0xF4, 0x3A, 0x40, 0xF4, 0x21, 0x41, 0xF4 };
    snprintf(n, sizeof n, "%s/TRACE", dir); mtr = fopen(n, "w");
    for (int i = 0; i < 0xFC00; i++) B0[i] = i * 7 + (i >> 8);
    for (int i = 0; i < 55; i++) { u8 *b = B0 + 0xDC00 + i * 12; b[0] = i % 5 == 4 ? 3 : i % 3; b[1] = 0x11 << i % 4; if (i == 7) b[1] = 0x31; if (i < 45) memcpy(B0 + 0xDE94 + i * 8, i % 5 == 4 ? "        " : "A NAME  ", 8); }
    memset(B0 + 0x2200, getenv("BUILT") ? 255 : 0, 8); B0[0x2202] = 7; B0[0x2204] = getenv("BUILT") ? 255 : 3;
    B0[0x9000] = 0; B0[0x9001] = 0x91; B0[0x9100] = 0x22; B0[0x9101] = 0x54; B0[0x9102] = 0x92; /* KSVEC, the scan, KREP + 4 */
    snprintf(n, sizeof n, "%s/BANK0", dir); if ((h = fopen(n, "rb"))) { fread(B0, 1, sizeof B0, h); fclose(h); }
    static const u8 set[] = { 1, 80, 0x60, 15, 0, 102, 60, 8, 0, 1 }, dev[] = { 8, 9, 0, 0x90 };
    memcpy(M + 0xF000, set, 10); if (getenv("MONO")) M[0xF000] = 0; M[0xF010] = 20; M[0xF011] = 3; memcpy(M + 0xF020, dev, 4);
    memset(M + 0xE836, 0, 64); memcpy(M + 0xE800 + (cpm3 ? 99 : 54), "C128\x11", 5);
    ww(0xF60A, 0xF620); ww(0xF60C, 0xF620); ww(0xF62B, 32);         /* drive M:'s DPB: a disk, not the RAM disk (CONFIG would ask) */
    M[0xE806] = 0xC3; ww(0xE807, 0xF300); if (cpm3) { M[0xF300] = 0x21; ww(0xF301, 0xF350); memcpy(B0 + 0xF350, cst, sizeof cst); } else memcpy(M + 0xF300, cst, sizeof cst);
    memcpy(M + 0xF500, "CRT   \x03\0LPT   \0\0RS232 \0\0\0", 25);
    M[4] = 0; memset(M + 0xD200, 0, 256); M[0xD200] = 0xC3; M[0xD206] = 127;
}
static void mend(const char *why) {
    char n[600]; FILE *h; fprintf(mtr, "%s drive %02X\n", why, M[4]); mlog("mode", 0xF000, 10); mlog("keys", 0xF010, 2); mlog("devices", 0xF020, 4); mlog("table", 0xF500, 24); mlog("stub", 0xFFA0, 48);
    fclose(mtr); snprintf(n, sizeof n, "%s/BANK0", dir); h = fopen(n, "wb"); fwrite(B0, 1, sizeof B0, h); fclose(h);
}
static void mcall(void) { /* CONMODE */
    int c = r[1], e = r[3], no = getenv("BUILT") != 0; u8 a = 0; u16 hl = HL, de = DE;
    if (c == 0) { a = 17; hl = 0xF000; de = 0xF010; s16(0, 0xF020); s16(1, de); }
    else if (c == 1) mlog("apply", 0xF000, 10);
    else if (c == 2) { memcpy(M + 0xF020, M + de, 2); mlog("drives", de, 2); }
    else if (c == 3) { unsigned x = r[0] * 65536u + de; for (int i = 0; i < (de & 0xFF ? 1024 : de ? 1024 : 2048); i++) x = x * 31 + M[(u16)(hl + i)]; fprintf(mtr, "font %02X %04X %08X\n", r[0], de, x); }
    else if (c == 4) { for (int i = 0; i < 2048; i++) M[(u16)(hl + i)] = i * 13 + (i >> 8); fprintf(mtr, "read font %04X\n", de); }
    else if (c == 5) fprintf(mtr, "built-in font\n");
    else if (c == 9) fprintf(mtr, "play %02X\n", e);
    else if (c == 6) { if (e == 0xFE) a = mview; else { mview = e; fprintf(mtr, "vic %02X\n", e); } }
    else if (c == 7) { if (de < 0x1000) die("the Z80's ROM is there"); memcpy(B0 + de, M + hl, r[0]); fprintf(mtr, "bank0 %04X %d\n", de, r[0]); }
    else if (c == 8) { if (hl < 0x1000) die("the Z80's ROM is there"); memcpy(M + de, B0 + hl, r[0]); }
    else if (c == 10 && e == 0x3F) a = mrows;
    else if (c == 10 && e == 0xFF) a = mpen ? 0 : 255;
    else if (c == 10 && e == 5) { a = no ? 2 : 5; hl = 0x2107; }
    else if (c == 10) { a = no ? 2 : e < 5 && e && !M[0xF000] ? 1 : 0; if (!a && e >> 4 == 3) mrows = e & 15; if (!a && e < 5) mpen = e; fprintf(mtr, "mouse %02X -> %d\n", e, a); }
    else die("a CONMODE this does not know");
    r[7] = a; s16(2, hl); F = 0x55; if (c) { s16(0, 0x5555); s16(1, 0x5555); }
}
static int mbdos(void) { /* what bdos() has not, or what is worth a note */
    u16 f = DE;
    if (r[1] == 14) { fprintf(mtr, "drive %c\n", 'A' + r[3]); return 0; }
    if (r[1] == 48) { s16(2, 0); r[7] = 0; return 1; }
    if (r[1] == 49) { if (M[f + 1] != 255) die("SCB"); fprintf(mtr, "scb %02X = %02X\n", M[f], M[f + 2]); return 1; }
    if (r[1] == 50) { if (M[f] != 20) die("BDOS 50"); s16(2, 0xF500); return 1; }
    return 0;
}
static void show(const char *why) {
    if (mbios) mend(SP == 0xDA00 ? "back to the CCP" : why);
    if (getenv("Z80DUMP")) { FILE *h = fopen(getenv("Z80DUMP"), "wb"); if (h) { fwrite(VM, 1, 65536, h); fwrite(M, 1, 65536, h); fclose(h); } } /* the VDC's memory, then ours */
    if (vdc && why[0] == 'k' && !getenv("Z80TEXT")) { /* Z80TEXT: what went through the BDOS instead */
        for (int i = 0; i < 25; i++) { fwrite(VM + i * cols, 1, cols, stdout); putchar('\n'); }
        for (int i = 0; i < 25; i++) { for (int j = 0; j < cols; j++) printf("%02x", VM[0x800 + i * cols + j]); putchar('\n'); }
    } else
    for (int i = 0; i < 25; i++) { fwrite(scr[i], 1, cols, stdout); putchar('\n'); }
    printf("%s %d %d bells %d cycles %llu\n", why, row, col, bells, cyc); if (drives) dsave(); exit(0);
}
#define k k_
static u8 nextkey(void) { if (k == nk) show("keys"); return keys[k++]; }
/* BIOS8502's command 13: a program in bank 0 for the 8502 (the GSX driver's), up to its last RTS. I/O at D000-DFFF. The
 * instructions such programs have used; another one stops the run. Its time is counted as the Z80's, 2 MHz for both. */
static u8 rd65(u16 a) { return a >> 12 == 13 ? ioin(a) : M[a]; }
static void wr65(u16 a, u8 v) { if (a >> 12 == 13) ioout(a, v); else M[a] = v; }
static void run8502(u16 pc) {
    u8 a = 0, x = 0, y = 0, s = 0xFF, c = 0, nf = 0, zf = 0, v = 0; int depth = 0; long n = 0;
#define NZ(q) (nf = (q) >> 7, zf = !(u8)(q))
#define PU(q) (M[0x100 + s--] = (q))
#define PO() (M[0x100 + ++s])
    for (;;) {
        u8 op = M[pc], b = M[(u16)(pc + 1)]; u16 w = b | M[(u16)(pc + 2)] << 8, ea = 0; int t;
        if (++n > 5000000) die("the 8502 does not end");
        cyc += 4;
#define BR(q) { pc += 2; if (q) pc += (signed char)b; continue; }
        switch (op) {
        case 0x10: BR(!nf) case 0x30: BR(nf) case 0x90: BR(!c) case 0xB0: BR(c) case 0xD0: BR(!zf) case 0xF0: BR(zf)
        case 0xEA: pc++; continue;
        case 0x20: PU((pc + 2) >> 8); PU((pc + 2) & 255); pc = w; depth++; continue;
        case 0x4C: pc = w; continue;
        case 0x6C: pc = M[w] | M[(w & 0xFF00) | ((w + 1) & 255)] << 8; continue;
        case 0x60: if (!depth--) return; pc = PO(); pc |= PO() << 8; pc++; continue;
        case 0x08: PU(nf << 7 | v << 6 | zf << 1 | c); pc++; continue;
        case 0x28: t = PO(); nf = t >> 7; v = t >> 6 & 1; zf = t >> 1 & 1; c = t & 1; pc++; continue;
        case 0x48: PU(a); pc++; continue; case 0x68: a = PO(); NZ(a); pc++; continue;
        case 0x18: c = 0; pc++; continue; case 0x38: c = 1; pc++; continue;
        case 0xAA: x = a; NZ(x); pc++; continue; case 0xA8: y = a; NZ(y); pc++; continue;
        case 0x8A: a = x; NZ(a); pc++; continue; case 0x98: a = y; NZ(a); pc++; continue;
        case 0xCA: x--; NZ(x); pc++; continue; case 0xE8: x++; NZ(x); pc++; continue;
        case 0x88: y--; NZ(y); pc++; continue; case 0xC8: y++; NZ(y); pc++; continue;
        case 0x0A: c = a >> 7; a <<= 1; NZ(a); pc++; continue; case 0x4A: c = a & 1; a >>= 1; NZ(a); pc++; continue;
        case 0x2A: t = a << 1 | c; c = a >> 7; a = t; NZ(a); pc++; continue; case 0x6A: t = a >> 1 | c << 7; c = a & 1; a = t; NZ(a); pc++; continue;
        case 0xA0: y = b; NZ(y); pc += 2; continue; case 0xA2: x = b; NZ(x); pc += 2; continue;
        case 0xE0: t = x - b; c = t >= 0; NZ(t); pc += 2; continue; case 0xC0: t = y - b; c = t >= 0; NZ(t); pc += 2; continue;
        }
        { int mode = op >> 2 & 7, imm = 0;
          int xy = (op & 0xDF) == 0x96 || (op & 0xDF) == 0x9E;   /* LDX, STX: by Y */
          switch (mode) {
          case 1: ea = b; pc += 2; break; case 3: ea = w; pc += 3; break;
          case 5: ea = (u8)(b + (xy ? y : x)); pc += 2; break; case 7: ea = w + (xy ? y : x); pc += 3; break;
          case 2: if ((op & 3) != 1) goto bad; imm = 1; ea = pc + 1; pc += 2; break;
          case 6: if ((op & 3) != 1) goto bad; ea = w + y; pc += 3; break;
          case 4: if ((op & 3) != 1) goto bad; ea = (M[b] | M[(u8)(b + 1)] << 8) + y; pc += 2; break;
          default: goto bad;
          }
          if ((op & 3) == 1) {
              if (op >> 5 == 4) { wr65(ea, a); continue; }
              t = imm ? M[ea] : rd65(ea);
              switch (op >> 5) {
              case 0: a |= t; break; case 1: a &= t; break; case 2: a ^= t; break; case 5: a = t; break;
              case 6: t = a - t; c = t >= 0; NZ(t); continue;
              case 7: t ^= 255; /* fall through */
              case 3: { int q = a + t + c; v = (~(a ^ t) & (a ^ q)) >> 7 & 1; c = q > 255; a = q; } break;
              }
              NZ(a); continue;
          }
          if ((op & 3) == 2) {
              if (op >> 5 == 4) { wr65(ea, x); continue; }
              t = rd65(ea);
              switch (op >> 5) {
              case 0: c = t >> 7; t <<= 1; break; case 1: { int q = t << 1 | c; c = t >> 7; t = q; } break;
              case 2: c = t & 1; t >>= 1; break; case 3: { int q = t >> 1 | c << 7; c = t & 1; t = q; } break;
              case 5: x = t; NZ(x); continue; case 6: t--; break; case 7: t++; break;
              }
              t &= 255; NZ(t); wr65(ea, t); continue;
          }
          if ((op & 3) == 0) {
              if (op >> 5 == 4) { wr65(ea, y); continue; }
              t = rd65(ea);
              if (op >> 5 == 1) { nf = t >> 7; v = t >> 6 & 1; zf = !(a & t); continue; }
              if (op >> 5 == 5) { y = t; NZ(y); continue; }
              if (op >> 5 == 6) { t = y - t; c = t >= 0; NZ(t); continue; }
              if (op >> 5 == 7) { t = x - t; c = t >= 0; NZ(t); continue; }
          }
        }
bad:    die("an 8502 instruction this does not know");
    }
}
int main(int argc, char **argv) {
    kmat = getenv("KEYMAT");
    FILE *h; char args[128] = "";
    if (argc > 1 && !strcmp(argv[1], "-t")) { tty = 1; argv[1] = argv[2]; argv[2] = argv[3]; argv[3] = "/dev/null"; }
    if (argc < 4) return 2;
    dir = argv[2];
    for (int i = 4; i < argc; i++) {
        if (!strcmp(argv[i], "-c")) cols = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-n")) web = argv[++i];
        else if (!strcmp(argv[i], "-s")) tstand = 1;
        else if (!strcmp(argv[i], "-m")) mbios = 1;
        else if (!strcmp(argv[i], "-v")) vdc = 1;
        else if (!strcmp(argv[i], "-3")) cpm3 = 1;
        else if (!strcmp(argv[i], "-f")) full = atol(argv[++i]);
        else { strcat(args, " "); strcat(args, argv[i]); }
    }
    memset(M, tty ? 0 : 0xA5, sizeof M); memset(scr, ' ', sizeof scr);
    if (!(h = fopen(argv[1], "rb"))) return 2;
    fread(M + 0x100, 1, 0xD000, h); fclose(h);
    if (!(h = fopen(argv[3], "rb"))) return 2;
    nk = fread(keys, 1, sizeof keys, h); fclose(h);
    M[0] = 0xC3; ww(1, 0xE803); M[5] = 0xC3; ww(6, 0xDA06);
    M[0x80] = strlen(args); strcpy((char *)M + 0x81, args);
    for (char *c = (char *)M + 0x81; *c; c++) *c = toupper(*c);
    fcb(0x6C, fcb(0x5C, args)); M[0x7C] = 0; /* as the CCP reads them */
    memcpy(M + 0xE836, "C128\x09", 5); ww(0xF000, 0); M[0xF001] = cols;
    for (int i = 1; i < 5; i++) { M[0xE800 + 3 * i] = 0xC3; ww(0xE801 + 3 * i, 0xF380 + i); } /* WBOOT to CONOUT; a program may put its own there (TERM) */
    if (vdc) { char p[600]; snprintf(p, sizeof p, "%s/VDC", dir); if ((h = fopen(p, "rb"))) { fread(VM, 1, 65536, h); fclose(h); } } /* what is in it before */
    if (vdc) { static const u8 kint[] = { 0xED, 0x73, 0x3E, 0xF1, 0x31, 0x3E, 0xF1, 0xE5, 0x2A, 0xFE, 0xF0, 0x23, 0x22, 0xFE, 0xF0, 0xE1, 0xED, 0x7B, 0x3E, 0xF1, 0xFB, 0xC9 } /* its own stack, as kbd.z80's */;
        banks = iff = 1; memset(B0, 0x76, sizeof B0); B0[0x2606] = 159; /* the disk cache's sectors */
        if (getenv("V64")) vr[28] = 0x3F; /* a 64K VDC */
        if (getenv("PRT")) for (int i = 0; i < 3; i++) B0[0x2201 + i] = getenv("PRT")[i] - '0'; /* the printer: device, secondary address, all as it is */
        memcpy(M + 0xF100, kint, sizeof kint); ww(0xF0FE, 0); M[0xFDFD] = 0xC3; ww(0xFDFE, 0xF100); }
    if (mbios) mstart();
    dload(0, "D8"); dload(1, "D9"); dload(2, "D8B");
    SP = 0xD9FE; ww(SP, 0); PC = 0x100;
    for (;;) {
        if (cyc > (getenv("Z80MAX")?strtoull(getenv("Z80MAX"),0,10):4000000000ull)) die("too long");
        if (!mbios) {
            if (PC == 0 && rw(0xE804) != 0xF381) PC = rw(0xE804);
            if (PC > 0xF380 && PC < 0xF385) PC = 0xE800 + 3 * (PC - 0xF380);
            else if (PC > 0xE800 && PC < 0xE80D && !((PC - 0xE800) % 3) && rw(PC + 1) != 0xF380 + (PC - 0xE800) / 3) PC = rw(PC + 1);
        }
        switch (PC) {
        case 0xE803: show("exit"); break;
        case 0: if (tty) return 0; show("exit"); break;
        case 0xDA06: if (!mbios || !mbdos()) bdos(); PC = pop(); break;
        case 0xD200: if (!mbios) goto run; fprintf(mtr, "the CCP does %d \"%s\" C %02X at %02X%02X\n", M[0xD207], (char *)M + 0xD208, r[1], M[0xD289], M[0xD288]); show("CCP"); break;
        case 0xE85A: if (!mbios) goto run; mcall(); PC = pop(); break;
        case 0xE806: if (vdc) { static int turn; if (k == nk) show("keys"); if (keys[k] == 255) { static int w; r[7] = 0; if (++w == 200) { w = 0; k++; } } else r[7] = ++turn & 1 ? 0 : 255; PC = pop(); break; }
            r[7] = wtcp == 2 && k < nk ? 255 : 0; PC = pop(); break;
        case 0xE809: r[7] = nextkey(); PC = pop(); break;
        case 0xE80C: if (tty) putchar(r[1] & 127); else out(r[1]); r[7] = 0x55; s16(0, 0x5555); s16(1, 0x5555); s16(2, 0x5555); F = 0x55; PC = pop(); break;
        case 0xE833:
            if (mbios) { mcall(); PC = pop(); break; }
            if (banks && (r[1] == 7 || r[1] == 8)) { if ((r[1] == 7 ? DE : HL) < 0x1000) die("the Z80's ROM is there"); u8 *b = B0 + (r[1] == 7 ? DE : HL), *m = M + (r[1] == 7 ? HL : DE); if (r[1] == 7) memcpy(b, m, r[0]); else memcpy(m, b, r[0]); }
            if (banks && r[1] == 10 && getenv("MOUSE")) { /* MOUSE="dx,dy,buttons ...": a step each time the buttons are read; B0 2100 on: as bank0.z80's MX to MBUT */
                static const char *mo; static int mon; int dx, dy, bu, len; if (!mo) mo = getenv("MOUSE");
                if (r[3] == 5) { s16(2, 0x2107); PC = pop(); break; }
                if (r[3] == 255 && mon) { if (sscanf(mo, " %d,%d,%d%n", &dx, &dy, &bu, &len) == 3) { mo += len; dx += B0[0x2100] | B0[0x2101] << 8; dy += B0[0x2102]; B0[0x2100] = dx; B0[0x2101] = dx >> 8; B0[0x2102] = dy; B0[0x2107] = bu; } r[7] = B0[0x2107]; }
                else if (r[3] == 255) r[7] = 255; else { mon = r[3]; r[7] = 0; }
                PC = pop(); break; }
            r[7] = vdc ? r[1] == 10 ? 255 : 16 : r[7]; s16(2, 0xF000); if (drives) { M[0xF020] = 8; M[0xF021] = 9; s16(0, 0xF020); } PC = pop(); break;
        case 0xFD20: if (banks && (r[7] == 13 || r[7] == 14)) { int was = bank; setbank(0); run8502(r[7] == 13 ? 0x0D00 : M[0xFD09] | M[0xFD0A] << 8); setbank(was); if (iff) iff = 1; PC = pop(); break; }
            if (!drives) goto run; b85(); PC = pop(); break;
        case 0xE81B: if (mbios) { s16(2, r[1] < 3 || r[1] == 12 ? 0xF600 : 0); PC = pop(); break; }
            s16(2, drives && getenv("DRAM") && r[1] == 12 ? 0xF030 : 0); PC = pop(); break;
        default: run:
            if (PC >= 0xDA00 && !(banks && ((PC >= 0xF100 && PC < 0xF120) || PC >= 0xFD00))) die("ran off");
            { u8 op = M[PC]; static unsigned long long due = 5000; step();
              if (op == 0xFB) iff = 2; else if (op == 0xF3) iff = 0; else if (iff == 2) iff = 1;
              if (banks && iff == 1 && cyc > due) { due = cyc + 5003; iff = 0; push(PC); PC = 0xFDFD; } }
        }
    }
}
