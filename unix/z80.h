/* z80.h - a Z80, all instructions (the undocumented ones too), for cpm128.c
 *
 * Whoever includes it has rd(a), wr(a, v), in(port), out(port, v) and `cyc`, which counts the clock cycles.
 * step() does one instruction, irq() an interrupt in mode 2. The flags' bits 3 and 5 are the result's (a real
 * Z80 takes them from elsewhere in a few cases). tests/test_unix.py compares it with tests/z80run.c's.
 */
enum { CF = 1, NF = 2, PF = 4, HF = 16, ZF = 64, SF = 128 };
static u8 R[8];                         /* B C D E H L F A */
static u8 R2[8];                        /* the second set */
static u16 PC, SP, XY[2];               /* IX, IY */
static u8 I, RR, iff1, iff2, im, eidly, halted;
#define PAIR(n) (R[n] << 8 | R[(n) + 1])
#define rBC PAIR(0)
#define rDE PAIR(2)
#define rHL PAIR(4)
#define FL R[6]
#define A_ R[7]
static void setp(int n, u16 v) { R[n] = v >> 8; R[n + 1] = v; }
static u8 fetch(void) { return rd(PC++); }
static u16 fetch16(void) { u16 v = fetch(); return v | fetch() << 8; }
static u16 rd16(u16 a) { return rd(a) | rd(a + 1) << 8; }
static void wr16(u16 a, u16 v) { wr(a, v); wr(a + 1, v >> 8); }
static void push(u16 v) { SP -= 2; wr16(SP, v); }
static u16 pop(void) { u16 v = rd16(SP); SP += 2; return v; }
static u8 szp[256], szf[256];           /* S, Z, bits 5 and 3; with the parity */
static void z80init(void) {
    for (int i = 0; i < 256; i++) {
        int p = i; p ^= p >> 4; p ^= p >> 2; p ^= p >> 1;
        szf[i] = (i & 0xA8) | (i ? 0 : ZF); szp[i] = szf[i] | (p & 1 ? 0 : PF);
    }
}
static void alu(int op, u8 v) {
    int c = FL & CF, a = A_, t;
    switch (op) {
    case 0: c = 0; /* fall through */
    case 1: t = a + v + c; A_ = t; FL = szf[A_] | ((a ^ v ^ t) & HF) | ((~(a ^ v) & (a ^ t) & 0x80) >> 5) | (t >> 8); break;
    case 2: case 7: c = 0; /* fall through */
    case 3: t = a - v - c; FL = szf[t & 255] | ((a ^ v ^ t) & HF) | (((a ^ v) & (a ^ t) & 0x80) >> 5) | NF | (t < 0); if (op != 7) A_ = t; break;
    case 4: A_ &= v; FL = szp[A_] | HF; break;
    case 5: A_ ^= v; FL = szp[A_]; break;
    case 6: A_ |= v; FL = szp[A_]; break;
    }
}
static u8 rot(int op, u8 v) {
    int c = FL & CF, o;
    switch (op) {
    case 0: o = v >> 7; v = v << 1 | o; break;
    case 1: o = v & 1; v = v >> 1 | o << 7; break;
    case 2: o = v >> 7; v = v << 1 | c; break;
    case 3: o = v & 1; v = v >> 1 | c << 7; break;
    case 4: o = v >> 7; v <<= 1; break;
    case 5: o = v & 1; v = (v >> 1) | (v & 128); break;
    case 6: o = v >> 7; v = v << 1 | 1; break;
    default: o = v & 1; v >>= 1;
    }
    FL = szp[v] | o; return v;
}
static u8 inc(u8 v) { v++; FL = (FL & CF) | szf[v] | (v == 0x80 ? PF : 0) | (v & 15 ? 0 : HF); return v; }
static u8 dec(u8 v) { v--; FL = (FL & CF) | szf[v] | (v == 0x7F ? PF : 0) | ((v & 15) == 15 ? HF : 0) | NF; return v; }
static int cond(int c) { static const u8 m[4] = { ZF, CF, PF, SF }; return ((FL & m[c >> 1]) != 0) == (c & 1); }
static u16 add16(u16 a, u16 b) { unsigned t = a + b; FL = (FL & (SF | ZF | PF)) | (((a ^ b ^ t) >> 8) & HF) | (t >> 16) | ((t >> 8) & 0x28); return t; }
static const u8 mcyc[256] = {
    4,10,7,6,4,4,7,4,4,11,7,6,4,4,7,4, 8,10,7,6,4,4,7,4,12,11,7,6,4,4,7,4, 7,10,16,6,4,4,7,4,7,11,16,6,4,4,7,4, 7,10,13,6,11,11,10,4,7,11,13,6,4,4,7,4,
    4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 7,7,7,7,7,7,4,7,4,4,4,4,4,4,7,4,
    4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4,
    5,10,10,10,10,11,7,11,5,10,10,4,10,17,7,11, 5,10,10,11,10,11,7,11,5,4,10,11,10,4,7,11, 5,10,10,19,10,11,7,11,5,4,10,4,10,4,7,11, 5,10,10,4,10,11,7,11,5,6,10,4,10,4,7,11 };
static void ed(void) {
    u8 op = fetch(); int y = op >> 3 & 7, p = y >> 1, t; unsigned hl = rHL, v, q;
    RR++; cyc += 4;
    if (op >= 0x40 && op < 0x80) switch (op & 7) {
    case 0: v = in(rBC); if (y != 6) R[y] = v; FL = (FL & CF) | szp[v]; cyc += 8; return;
    case 1: out(rBC, y == 6 ? 0 : R[y]); cyc += 8; return;
    case 2: v = p == 3 ? SP : PAIR(p * 2);
        if (y & 1) { q = hl + v + (FL & CF); t = (~(hl ^ v) & (hl ^ q) & 0x8000) != 0; FL = 0; }
        else { q = hl - v - (FL & CF); t = ((hl ^ v) & (hl ^ q) & 0x8000) != 0; FL = NF; }
        FL |= ((q >> 8) & 0xA8) | (q & 0xFFFF ? 0 : ZF) | (((hl ^ v ^ q) >> 8) & HF) | (t ? PF : 0) | (q >> 16 & 1); setp(4, q); cyc += 11; return;
    case 3: v = fetch16();
        if (!(y & 1)) wr16(v, p == 3 ? SP : PAIR(p * 2)); else if (p == 3) SP = rd16(v); else setp(p * 2, rd16(v));
        cyc += 16; return;
    case 4: v = A_; A_ = 0; alu(2, v); cyc += 4; return;
    case 5: PC = pop(); iff1 = iff2; cyc += 10; return;
    case 6: im = "\0\0\1\2\0\0\1\2"[y]; cyc += 4; return;
    default: switch (y) {
        case 0: I = A_; cyc += 5; return; case 1: RR = A_; cyc += 5; return;
        case 2: case 3: A_ = y == 2 ? I : RR; FL = (FL & CF) | szf[A_] | (iff2 ? PF : 0); cyc += 5; return;
        case 4: v = rd(hl); wr(hl, v >> 4 | A_ << 4); A_ = (A_ & 0xF0) | (v & 15); FL = (FL & CF) | szp[A_]; cyc += 14; return;
        case 5: v = rd(hl); wr(hl, v << 4 | (A_ & 15)); A_ = (A_ & 0xF0) | v >> 4; FL = (FL & CF) | szp[A_]; cyc += 14; return;
        default: cyc += 4; return;
        }
    }
    if (op >= 0xA0 && op < 0xC0 && (op & 7) < 4) {
        int d = y & 1 ? -1 : 1, rep = y & 2, bc = rBC;
        cyc += 12;
        switch (op & 3) {
        case 0: v = rd(hl); wr(rDE, v); setp(2, rDE + d); setp(4, hl + d); setp(0, --bc); v += A_;
            FL = (FL & (SF | ZF | CF)) | (bc & 0xFFFF ? PF : 0) | (v & 8) | (v << 4 & 32); if (rep && (bc & 0xFFFF)) { PC -= 2; cyc += 5; } return;
        case 1: v = rd(hl); t = (u8)(A_ - v); setp(4, hl + d); setp(0, --bc);
            FL = (FL & CF) | NF | (szf[t] & (SF | ZF)) | ((A_ ^ v ^ t) & HF) | (bc & 0xFFFF ? PF : 0); if (rep && (bc & 0xFFFF) && t) { PC -= 2; cyc += 5; } return;
        case 2: wr(hl, in(bc)); setp(4, hl + d); R[0]--; FL = (FL & CF) | NF | szf[R[0]]; if (rep && R[0]) { PC -= 2; cyc += 5; } return;
        default: v = rd(hl); R[0]--; out(rBC, v); setp(4, hl + d); FL = (FL & CF) | NF | szf[R[0]]; if (rep && R[0]) { PC -= 2; cyc += 5; } return;
        }
    }
    cyc += 4;
}
static void cb(u16 *ix) {
    u16 a = 0; u8 op, v; int y, z;
    if (ix) { a = *ix + (int8_t)fetch(); op = fetch(); cyc += 15; } else { op = fetch(); RR++; cyc += 4; a = rHL; }
    y = op >> 3 & 7; z = op & 7;
    if (ix || z == 6) { v = rd(a); if (!ix) cyc += op >> 6 == 1 ? 4 : 7; else if (op >> 6 != 1) cyc += 3; } else v = R[z == 7 ? 7 : z];
    switch (op >> 6) {
    case 0: v = rot(y, v); break;
    case 1: FL = (FL & CF) | HF | (v & 0x28) | (v >> y & 1 ? (y == 7 ? SF : 0) : ZF | PF); return;
    case 2: v &= ~(1 << y); break;
    default: v |= 1 << y;
    }
    if (ix || z == 6) wr(a, v);
    if (z != 6) R[z] = v;
}
static void step(void) {
    u8 op = fetch(), *h = R + 4; u16 *ix = 0, a, v; u8 xy[2]; int y, z, p, m; int8_t d;
    RR++; eidly = 0;
    while (op == 0xDD || op == 0xFD) { ix = XY + (op == 0xFD); op = fetch(); RR++; cyc += 4; }
    cyc += mcyc[op];
    if (op == 0xCB) { cb(ix); return; }
    if (op == 0xED) { ed(); return; }
    y = op >> 3 & 7; z = op & 7; p = y >> 1;
    m = (op >= 0x40 && op < 0xC0) ? z == 6 || (op < 0x80 && y == 6) : (op < 0x40 && y == 6 && z > 3 && z < 7);
    if (ix && !m) { xy[0] = *ix >> 8; xy[1] = *ix; h = xy; }        /* IXH, IXL for H, L */
#define REG(n) (*((n) == 4 || (n) == 5 ? h + (n) - 4 : R + (n)))
#define HX (h[0] << 8 | h[1])
#define EA() (ix ? (cyc += 8, *ix + (int8_t)fetch()) : rHL)
#define SETHX(q) do { u16 q_ = (q); h[0] = q_ >> 8; h[1] = q_; } while (0)
    if (op >= 0x40 && op < 0x80) {
        if (op == 0x76) { halted = 1; PC--; }
        else if (z == 6) { a = EA(); R[y] = rd(a); }
        else if (y == 6) { a = EA(); wr(a, R[z]); }
        else { u8 q = REG(z); REG(y) = q; }
    } else if (op >= 0x80 && op < 0xC0) alu(y, m ? rd(EA()) : REG(z));
    else if (op < 0x40) switch (z) {
    case 0:
        if (y == 0) break;
        if (y == 1) { for (int i = 6; i < 8; i++) { u8 q = R[i]; R[i] = R2[i]; R2[i] = q; } break; }
        d = fetch();
        if (y == 2 ? --R[0] != 0 : y == 3 || cond(y - 4)) { PC += d; if (y != 3) cyc += 5; }
        break;
    case 1:
        if (y & 1) SETHX(add16(HX, p == 3 ? SP : p == 2 ? HX : PAIR(p * 2)));
        else { v = fetch16(); if (p == 3) SP = v; else if (p == 2) SETHX(v); else setp(p * 2, v); }
        break;
    case 2: switch (y) {
        case 0: wr(rBC, A_); break; case 1: A_ = rd(rBC); break; case 2: wr(rDE, A_); break; case 3: A_ = rd(rDE); break;
        case 4: wr16(fetch16(), HX); break; case 5: SETHX(rd16(fetch16())); break;
        case 6: wr(fetch16(), A_); break; default: A_ = rd(fetch16());
        } break;
    case 3: d = y & 1 ? -1 : 1; if (p == 3) SP += d; else if (p == 2) SETHX(HX + d); else setp(p * 2, PAIR(p * 2) + d); break;
    case 4: if (m) { a = EA(); wr(a, inc(rd(a))); } else REG(y) = inc(REG(y)); break;
    case 5: if (m) { a = EA(); wr(a, dec(rd(a))); } else REG(y) = dec(REG(y)); break;
    case 6: if (m) { a = EA(); if (ix) cyc -= 3; wr(a, fetch()); } else REG(y) = fetch(); break;
    default: switch (y) {
        case 0: case 1: case 2: case 3: { u8 f = FL & (SF | ZF | PF); A_ = rot(y, A_); FL = f | (FL & CF) | (A_ & 0x28); } break;
        case 4: { u8 c = FL & CF, q = 0, l = A_ & 15, o = A_;
            if (l > 9 || FL & HF) q = 6; if (A_ > 0x99 || c) { q |= 0x60; c = CF; }
            A_ += FL & NF ? -q : q; FL = szp[A_] | (FL & NF) | c | ((o ^ A_ ^ q) & HF ? HF : 0); } break;
        case 5: A_ = ~A_; FL |= HF | NF; break;
        case 6: FL = (FL & (SF | ZF | PF)) | CF | (A_ & 0x28); break;
        default: FL = (FL & (SF | ZF | PF)) | (FL & CF ? HF : CF) | (A_ & 0x28);
        }
    } else switch (z) {
    case 0: if (cond(y)) { PC = pop(); cyc += 6; } break;
    case 1:
        if (!(y & 1)) { v = pop(); if (p == 3) { A_ = v >> 8; FL = v; } else if (p == 2) SETHX(v); else setp(p * 2, v); }
        else if (p == 0) PC = pop();
        else if (p == 1) for (int i = 0; i < 6; i++) { u8 q = R[i]; R[i] = R2[i]; R2[i] = q; }
        else if (p == 2) PC = HX; else SP = HX;
        break;
    case 2: v = fetch16(); if (cond(y)) PC = v; break;
    case 3: switch (y) {
        case 0: PC = fetch16(); break;
        case 2: v = fetch(); out(A_ << 8 | v, A_); break;
        case 3: v = fetch(); A_ = in(A_ << 8 | v); break;
        case 4: v = rd16(SP); wr16(SP, HX); SETHX(v); break;
        case 5: v = rDE; setp(2, rHL); setp(4, v); break;       /* never IX */
        case 6: iff1 = iff2 = 0; break;
        case 7: iff1 = iff2 = eidly = 1; break;
        } break;
    case 4: v = fetch16(); if (cond(y)) { push(PC); PC = v; cyc += 7; } break;
    case 5: if (y == 1) { v = fetch16(); push(PC); PC = v; } else push(p == 3 ? A_ << 8 | FL : p == 2 ? HX : PAIR(p * 2)); break;
    case 6: alu(y, fetch()); break;
    default: push(PC); PC = y * 8;
    }
    if (h == xy) *ix = xy[0] << 8 | xy[1];
}
static void irq(void) {
    if (halted) { halted = 0; PC++; }
    iff1 = iff2 = 0; push(PC); PC = im == 2 ? rd16(I << 8 | 0xFF) : 0x38; cyc += 19;
}
