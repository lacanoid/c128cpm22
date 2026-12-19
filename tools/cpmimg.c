/*
 * cpmimg - CP/M files on Commodore disk images, from the host.
 *
 *   cpmimg IMAGE [dir [PATTERN...]]   list the CP/M directory
 *   cpmimg IMAGE get [-t] PATTERN...  copy files out (into the current
 *                                     directory, lower-case names)
 *   cpmimg IMAGE put [-t] [-u N] FILE[=NAME.EXT]...
 *                                     copy files in (user N, default 0);
 *                                     a file of the same name is replaced
 *   cpmimg IMAGE era PATTERN...       erase files
 *   cpmimg IMAGE format [-3] [NAME]   make a new, empty CP/M disk (-3:
 *                                     a .d81 in CP/M 3's 1581 format)
 *
 * -t: text. get stops at the first ^Z and turns CR LF into LF; put turns
 * LF into CR LF. Without it, files are copied as they are, in whole
 * 128-byte records (CP/M keeps no byte count; the last record is padded
 * with ^Z on the way in).
 *
 * PATTERN: a CP/M name, * and ? allowed, with an optional user number
 * (3:*.COM); without one, user 0 (dir: all users).
 *
 * The format comes from the image's size (docs/STORAGE.md):
 *   .d81  ours (src/bios/fd1581.z80): 2K blocks, DSM 384, 256 entries,
 *         OFF 4 (DOS tracks 1-2), DOS track 40 skipped; known by its
 *         "CP/M AREA" partitions in the CBM directory. Any other .d81 is
 *         read as Commodore's CP/M 3 1581 format (later CP/M 3 versions,
 *         cxdisk.asm dpb$1581): 2K blocks, DSM 396, 128 entries, OFF 0,
 *         only the half of DOS track 40 with the CBM directory skipped
 *   .d64  Commodore's CP/M 3, 1541: 1K blocks, DSM 169, 64 entries
 *   .d71  Commodore's CP/M 3, 1571: 2K blocks, DSM 169, 128 entries
 * Our BIOS reads and writes all three (the .d64 and .d71 ones in a 1541
 * or 1571).
 *
 * Plain C99, no libraries beyond the C library. Copyright: MIT (LICENSE).
 */
#include <ctype.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SECTOR 256
#define MAXSEC 3200

struct fmt {
    const char *what;
    int kind;                   /* 64, 71, 81 */
    long size;                  /* image bytes (no error bytes) */
    int bls;                    /* block size */
    int dsm;                    /* last block */
    int drm;                    /* last directory entry */
    int exm;
};

static const struct fmt FMTS[] = {
    {"1541, C128 CP/M 3", 64, 174848, 1024, 169, 63, 0},
    {"1571, C128 CP/M 3", 71, 349696, 2048, 169, 127, 1},
    {"1581, this CP/M 2.2", 81, 819200, 2048, 384, 255, 0},
    {"1581, C128 CP/M 3", 83, 819200, 2048, 396, 127, 0},
};

static const struct fmt *F;
static unsigned char *img;
static long imgsize;
static long secofs[MAXSEC];     /* the data area's 256-byte sectors */
static int nsec;
static unsigned char *dir;      /* (drm+1)*32 bytes, a copy */
static int changed;

static void die(const char *f, ...)
{
    va_list ap;
    va_start(ap, f);
    fputs("cpmimg: ", stderr);
    vfprintf(stderr, f, ap);
    fputc('\n', stderr);
    va_end(ap);
    exit(1);
}

/* sectors on a 1541/1571 track (side 2 repeats side 1) */
static int gcrspt(int t)
{
    if (t > 35)
        t -= 35;
    return t <= 17 ? 21 : t <= 24 ? 19 : t <= 30 ? 18 : 17;
}

static long gcrofs(int t, int s)
{
    long o = 0;
    for (int i = 1; i < t; i++)
        o += gcrspt(i) * SECTOR;
    return o + (long)s * SECTOR;
}

static long d81ofs(int t, int s)
{
    return ((long)(t - 1) * 40 + s) * SECTOR;
}

/* the data area's sectors, in CP/M order */
static void mapsectors(void)
{
    nsec = 0;
    if (F->kind == 81) {
        /* CP/M track ct (from OFF 4 to 157) is half of DOS track ct/2+1,
         * plus 1 from track 40 on; 20 sectors from (ct & 1) * 20 */
        for (int ct = 4; ct < 158; ct++) {
            int t = ct / 2 + 1;
            if (t >= 40)
                t++;
            for (int s = 0; s < 20; s++)
                secofs[nsec++] = d81ofs(t, (ct & 1) * 20 + s);
        }
        return;
    }
    if (F->kind == 83) {
        /* CP/M 3 (c1581$adj): track t, plus 1 from 78 on, is half of
         * DOS track t/2+1; the skipped half is DOS track 40's first,
         * logical sectors 0-19 (header, BAM, directory) */
        for (int ct = 0; ct < 159; ct++) {
            int h = ct + (ct >= 78);
            for (int s = 0; s < 20; s++)
                secofs[nsec++] = d81ofs(h / 2 + 1, (h & 1) * 20 + s);
        }
        return;
    }
    /* CP/M 3's GCR map: DOS tracks in order, skew 5 in a track, without
     * track 1's positions 0, 1 and track 18's position 0 (each side) */
    int sides = F->kind == 71 ? 2 : 1;
    for (int t = 1; t <= 35 * sides; t++) {
        int n = gcrspt(t), f = (t - 1) % 35 + 1;
        for (int i = 0; i < n; i++) {
            if ((f == 1 && i < 2) || (f == 18 && i == 0))
                continue;
            secofs[nsec++] = gcrofs(t, (5 * i) % n);
        }
    }
}

static unsigned char *record(long n)    /* record n of the data area */
{
    if (n / 2 >= nsec)
        die("record %ld out of the disk", n);
    return img + secofs[n / 2] + (n & 1) * 128;
}

static int rpb(void) { return F->bls / 128; }
static int wide(void) { return F->dsm > 255; }
static int ndir(void) { return F->drm + 1; }
static int bpe(void) { return wide() ? 8 : 16; }     /* blocks an entry */
static int dirblocks(void) { return ndir() * 32 / F->bls; }

static int blockno(const unsigned char *e, int k)
{
    return wide() ? e[16 + 2 * k] | e[17 + 2 * k] << 8 : e[16 + k];
}

static void setblock(unsigned char *e, int k, int b)
{
    if (wide()) {
        e[16 + 2 * k] = b & 0xFF;
        e[17 + 2 * k] = b >> 8;
    } else
        e[16 + k] = b;
}

static void readdir(void)
{
    dir = malloc(ndir() * 32);
    for (int i = 0; i < ndir() * 32 / 128; i++)
        memcpy(dir + 128 * i, record(i), 128);
}

static void writedir(void)
{
    for (int i = 0; i < ndir() * 32 / 128; i++)
        memcpy(record(i), dir + 128 * i, 128);
}

static int isfile(const unsigned char *e) { return e[0] < 16; }

/* records in an entry: its last logical extent's */
static int entrecs(const unsigned char *e)
{
    return (e[12] & F->exm) * 128 + e[15];
}

static int extno(const unsigned char *e) { return (e[12] & 31) | e[14] << 5; }

/* "u:NAME.EXT" -> user (-1: none given), 11-byte name; 0 if bad */
static int parsename(const char *s, int *user, char name[11], int wild)
{
    const char *c = strchr(s, ':');
    *user = -1;
    if (c) {
        char *end;
        long u = strtol(s, &end, 10);
        if (end != c || u < 0 || u > 15)
            return 0;
        *user = (int)u;
        s = c + 1;
    }
    memset(name, ' ', 11);
    int i = 0, limit = 8;
    for (; *s; s++) {
        int ch = toupper((unsigned char)*s);
        if (ch == '.') {
            if (limit == 11)
                return 0;
            i = 8;
            limit = 11;
            continue;
        }
        if (ch == '*') {
            if (!wild)
                return 0;
            while (i < limit)
                name[i++] = '?';
            continue;
        }
        if (ch == '?' && !wild)
            return 0;
        if (ch <= ' ' || ch > '~' || strchr("<>,;:=[]%|()/\\", ch) || i >= limit)
            return 0;
        name[i++] = (char)ch;
    }
    return name[0] != ' ';
}

static int match(const char pat[11], const unsigned char *e)
{
    for (int i = 0; i < 11; i++)
        if (pat[i] != '?' && pat[i] != (e[1 + i] & 0x7F))
            return 0;
    return 1;
}

static void showname(const unsigned char *e, char *out)
{
    int k = 0;
    for (int i = 0; i < 8 && (e[1 + i] & 0x7F) != ' '; i++)
        out[k++] = e[1 + i] & 0x7F;
    if ((e[9] & 0x7F) != ' ') {
        out[k++] = '.';
        for (int i = 8; i < 11 && (e[1 + i] & 0x7F) != ' '; i++)
            out[k++] = e[1 + i] & 0x7F;
    }
    out[k] = 0;
}

static void used(unsigned char *map)
{
    memset(map, 0, F->dsm + 1);
    for (int b = 0; b < dirblocks(); b++)
        map[b] = 1;
    for (int i = 0; i < ndir(); i++) {
        unsigned char *e = dir + 32 * i;
        if (!isfile(e))
            continue;
        for (int k = 0; k < bpe(); k++) {
            int b = blockno(e, k);
            if (b && b <= F->dsm)
                map[b] = 1;
        }
    }
}

/* a file: its entries, by extent */
struct file {
    int user;
    unsigned char name[11];
    long recs;
};

static int samefile(const unsigned char *a, const unsigned char *b)
{
    if (a[0] != b[0])
        return 0;
    for (int i = 1; i < 12; i++)
        if ((a[i] & 0x7F) != (b[i] & 0x7F))
            return 0;
    return 1;
}

/* the file's data, records in extent order; returns the record count */
static long filedata(const unsigned char *first, unsigned char **out)
{
    int order[1024], n = 0;
    for (int i = 0; i < ndir(); i++)
        if (isfile(dir + 32 * i) && samefile(dir + 32 * i, first))
            order[n++] = i;
    for (int a = 1; a < n; a++)          /* by extent number */
        for (int b = a; b > 0 && extno(dir + 32 * order[b - 1]) > extno(dir + 32 * order[b]); b--) {
            int t = order[b];
            order[b] = order[b - 1];
            order[b - 1] = t;
        }
    long total = 0;
    for (int k = 0; k < n; k++)
        total += entrecs(dir + 32 * order[k]);
    *out = malloc(total * 128 + 1);
    long r0 = 0;
    for (int k = 0; k < n; k++) {
        unsigned char *e = dir + 32 * order[k];
        int nr = entrecs(e);
        for (int r = 0; r < nr; r++) {
            int b = blockno(e, r / rpb());
            if (!b || b > F->dsm)
                die("a bad block number in the directory");
            memcpy(*out + 128 * (r0 + r), record((long)b * rpb() + r % rpb()), 128);
        }
        r0 += nr;
    }
    return total;
}

/* the first entry of each file matching (user, pattern) */
static int firsts(int user, const char pat[11], int *out)
{
    int n = 0;
    for (int i = 0; i < ndir(); i++) {
        unsigned char *e = dir + 32 * i;
        if (!isfile(e) || (user >= 0 && e[0] != user) || !match(pat, e))
            continue;
        int seen = 0;
        for (int k = 0; k < n && !seen; k++)
            seen = samefile(dir + 32 * out[k], e);
        if (!seen)
            out[n++] = i;
    }
    return n;
}

static int cmpent(const void *a, const void *b)
{
    const unsigned char *x = dir + 32 * *(const int *)a, *y = dir + 32 * *(const int *)b;
    if (x[0] != y[0])
        return x[0] - y[0];
    for (int i = 1; i < 12; i++)
        if ((x[i] & 0x7F) != (y[i] & 0x7F))
            return (x[i] & 0x7F) - (y[i] & 0x7F);
    return 0;
}

static long filerecs(const unsigned char *first)
{
    long n = 0;
    for (int i = 0; i < ndir(); i++)
        if (isfile(dir + 32 * i) && samefile(dir + 32 * i, first))
            n += entrecs(dir + 32 * i);
    return n;
}

static void cmd_dir(int argc, char **argv)
{
    int idx[1024], n = 0;
    if (argc == 0) {
        char all[11];
        memset(all, '?', 11);
        n = firsts(-1, all, idx);
    } else
        for (int a = 0; a < argc; a++) {
            int u, m;
            char pat[11];
            if (!parsename(argv[a], &u, pat, 1))
                die("%s: not a CP/M name", argv[a]);
            m = firsts(u, pat, idx + n);
            n += m;
        }
    qsort(idx, n, sizeof idx[0], cmpent);
    for (int k = 0; k < n; k++) {
        unsigned char *e = dir + 32 * idx[k];
        char name[13];
        long recs = filerecs(e);
        long kb = (recs * 128 + F->bls - 1) / F->bls * (F->bls / 1024);
        showname(e, name);
        printf("%2d:%-12s %5ldK %6ld records%s%s\n", e[0], name, kb, recs,
               e[9] & 0x80 ? " R/O" : "", e[10] & 0x80 ? " SYS" : "");
    }
    unsigned char *map = malloc(F->dsm + 1);
    used(map);
    int free_ = 0;
    for (int b = 0; b <= F->dsm; b++)
        free_ += !map[b];
    int nfree = 0;
    for (int i = 0; i < ndir(); i++)
        nfree += dir[32 * i] == 0xE5;
    printf("%d file%s; %dK free, %d of %d directory entries free (%s)\n", n,
           n == 1 ? "" : "s", free_ * (F->bls / 1024), nfree, ndir(), F->what);
}

static void cmd_get(int argc, char **argv, int text)
{
    int got = 0;
    for (int a = 0; a < argc; a++) {
        int u, idx[1024], n;
        char pat[11];
        if (!parsename(argv[a], &u, pat, 1))
            die("%s: not a CP/M name", argv[a]);
        n = firsts(u < 0 ? 0 : u, pat, idx);
        if (!n)
            die("%s: no such file", argv[a]);
        for (int k = 0; k < n; k++) {
            unsigned char *e = dir + 32 * idx[k], *data;
            char name[13];
            long len = filedata(e, &data) * 128;
            showname(e, name);
            for (char *p = name; *p; p++)
                *p = (char)tolower((unsigned char)*p);
            FILE *f = fopen(name, "wb");
            if (!f)
                die("%s: %s", name, strerror(errno));
            if (text) {
                for (long i = 0; i < len && data[i] != 0x1A; i++)
                    if (!(data[i] == '\r' && i + 1 < len && data[i + 1] == '\n'))
                        fputc(data[i], f);
            } else
                fwrite(data, 1, len, f);
            if (fclose(f))
                die("%s: %s", name, strerror(errno));
            free(data);
            got++;
        }
    }
    printf("%d file%s copied out\n", got, got == 1 ? "" : "s");
}

static void erase(int user, const char name[11])
{
    for (int i = 0; i < ndir(); i++) {
        unsigned char *e = dir + 32 * i;
        if (isfile(e) && e[0] == user && match(name, e)) {
            e[0] = 0xE5;
            changed = 1;
        }
    }
}

/* every 4th entry is an SFCB on a disk with date stamps (CP/M 3) */
static int sfcbslot(int i)
{
    if (i % 4 != 3)
        return 0;
    for (int j = 3; j < ndir(); j += 4)
        if (dir[32 * j] == 0x21)
            return 1;
    return 0;
}

static void putfile(int user, const char name[11], const unsigned char *data, long len)
{
    long nrec = (len + 127) / 128;
    int nblk = (int)((nrec + rpb() - 1) / rpb());
    int per = 128 * (F->exm + 1);       /* records an entry */
    int nent = nrec ? (int)((nrec + per - 1) / per) : 1;
    unsigned char *map = malloc(F->dsm + 1);
    int *blocks = malloc(sizeof(int) * (nblk + 1)), *slots = malloc(sizeof(int) * nent);
    char shown[13];
    unsigned char tmp[12];
    tmp[0] = 0;
    memcpy(tmp + 1, name, 11);
    showname(tmp, shown);

    erase(user, name);
    used(map);
    for (int b = 0, k = 0; k < nblk; b++) {
        if (b > F->dsm)
            die("%s: disk full (%d blocks needed)", shown, nblk);
        if (!map[b])
            blocks[k++] = b;
    }
    for (int i = 0, k = 0; k < nent; i++) {
        if (i >= ndir())
            die("%s: directory full", shown);
        if (dir[32 * i] == 0xE5 && !sfcbslot(i))
            slots[k++] = i;
    }
    for (long r = 0; r < nrec; r++) {
        unsigned char *rec = record((long)blocks[r / rpb()] * rpb() + r % rpb());
        long n = len - r * 128 < 128 ? len - r * 128 : 128;
        memset(rec, 0x1A, 128);
        memcpy(rec, data + r * 128, n);
    }
    for (int x = 0; x < nent; x++) {
        unsigned char *e = dir + 32 * slots[x];
        long n = nrec - (long)per * x;
        if (n > per)
            n = per;
        int ext = x * (F->exm + 1) + (n ? (int)((n - 1) / 128) : 0);
        memset(e, 0, 32);
        e[0] = user;
        memcpy(e + 1, name, 11);
        e[12] = ext & 31;
        e[14] = ext >> 5;
        e[15] = (unsigned char)(n - (ext & F->exm) * 128);
        for (int k = 0; k < bpe() && x * bpe() + k < nblk; k++)
            setblock(e, k, blocks[x * bpe() + k]);
    }
    changed = 1;
    free(map);
    free(blocks);
    free(slots);
}

static unsigned char *slurp(const char *path, long *len)
{
    FILE *f = fopen(path, "rb");
    if (!f)
        die("%s: %s", path, strerror(errno));
    size_t cap = 65536, n = 0, got;
    unsigned char *b = malloc(cap);
    while ((got = fread(b + n, 1, cap - n, f)) > 0) {
        n += got;
        if (n == cap)
            b = realloc(b, cap *= 2);
    }
    fclose(f);
    *len = (long)n;
    return b;
}

static void cmd_put(int argc, char **argv, int text, int user)
{
    for (int a = 0; a < argc; a++) {
        char *path = argv[a], *eq = strchr(path, '='), cname[300];
        if (eq) {
            *eq = 0;
            snprintf(cname, sizeof cname, "%s", eq + 1);
        } else {
            const char *base = strrchr(path, '/');
            snprintf(cname, sizeof cname, "%s", base ? base + 1 : path);
        }
        int u;
        char name[11];
        if (!parsename(cname, &u, name, 0))
            die("%s: not a CP/M name (give one: FILE=NAME.EXT)", cname);
        if (u < 0)
            u = user;
        long len;
        unsigned char *data = slurp(path, &len);
        if (text) {
            unsigned char *t = malloc(2 * len + 1);
            long k = 0;
            for (long i = 0; i < len; i++) {
                if (data[i] == '\n' && (i == 0 || data[i - 1] != '\r'))
                    t[k++] = '\r';
                t[k++] = data[i];
            }
            if (k % 128 == 0)
                t[k++] = 0x1A;          /* an end mark even when it fits */
            free(data);
            data = t;
            len = k;
        }
        putfile(u, name, data, len);
        free(data);
    }
    printf("%d file%s copied in\n", argc, argc == 1 ? "" : "s");
}

static void cmd_era(int argc, char **argv)
{
    for (int a = 0; a < argc; a++) {
        int u, idx[1024];
        char pat[11];
        if (!parsename(argv[a], &u, pat, 1))
            die("%s: not a CP/M name", argv[a]);
        if (u < 0)
            u = 0;
        if (!firsts(u, pat, idx))
            die("%s: no such file", argv[a]);
        erase(u, pat);
    }
}

/* the CBM side of a new disk */
static void pet(unsigned char *d, const char *s, int n)
{
    int i = 0;
    for (; s[i] && i < n; i++)
        d[i] = (unsigned char)toupper((unsigned char)s[i]);
    for (; i < n; i++)
        d[i] = 0xA0;
}

static void format(const char *name)
{
    memset(img, 0, imgsize);
    for (int i = 0; i < nsec; i++)
        memset(img + secofs[i], 0xE5, SECTOR);
    if (F->kind == 81) {
        /* header 40/0, BAM 40/1-2, directory 40/3 with two partitions
         * over the CP/M area (tracks 3-39, 41-80), as tools/mkd64.py */
        unsigned char *h = img + d81ofs(40, 0);
        h[0] = 40, h[1] = 3, h[2] = 0x44;
        pet(h + 4, name, 16);
        h[0x14] = h[0x15] = 0xA0;
        h[0x16] = '0', h[0x17] = '0', h[0x18] = 0xA0;
        h[0x19] = '3', h[0x1A] = 'D', h[0x1B] = h[0x1C] = 0xA0;
        for (int half = 0; half < 2; half++) {
            unsigned char *b = img + d81ofs(40, 1 + half);
            b[0] = half ? 0 : 40, b[1] = half ? 0xFF : 2;
            b[2] = 0x44, b[3] = 0xBB, b[4] = '0', b[5] = '0', b[6] = 0xC0;
            for (int t = 1 + 40 * half; t <= 40 + 40 * half; t++) {
                unsigned char *e = b + 0x10 + 6 * (t - 1 - 40 * half);
                int freeall = t <= 2;   /* the system tracks: CBM files */
                if (t == 40) {
                    e[0] = 36;          /* 40/0-3 used */
                    e[1] = 0xF0, e[2] = e[3] = e[4] = e[5] = 0xFF;
                } else if (freeall) {
                    e[0] = 40;
                    e[1] = e[2] = e[3] = e[4] = e[5] = 0xFF;
                }
            }
        }
        unsigned char *d = img + d81ofs(40, 3);
        d[0] = 0, d[1] = 0xFF;
        static const struct { const char *n; int first, last; } P[2] = {
            {"CP/M AREA 1", 3, 39}, {"CP/M AREA 2", 41, 80}};
        for (int p = 0; p < 2; p++) {
            unsigned char *e = d + 32 * p;
            int blocks = (P[p].last - P[p].first + 1) * 40;
            e[2] = 0x85, e[3] = P[p].first, e[4] = 0;
            pet(e + 5, P[p].n, 16);
            e[30] = blocks & 0xFF, e[31] = blocks >> 8;
        }
    } else if (F->kind == 83) {
        /* CP/M 3's 1581: a CBM header and BAM (on the half of track 40
         * CP/M leaves alone) that say every sector is used */
        unsigned char *h = img + d81ofs(40, 0);
        memset(h, 0, 20 * SECTOR);
        h[0] = 40, h[1] = 3, h[2] = 0x44;
        pet(h + 4, name, 16);
        h[0x14] = h[0x15] = 0xA0;
        h[0x16] = '6', h[0x17] = '5', h[0x18] = 0xA0;
        h[0x19] = '3', h[0x1A] = 'D', h[0x1B] = h[0x1C] = 0xA0;
        for (int half = 0; half < 2; half++) {
            unsigned char *b = img + d81ofs(40, 1 + half);
            b[0] = half ? 0 : 40, b[1] = half ? 0xFF : 2;
            b[2] = 0x44, b[3] = 0xBB, b[4] = '6', b[5] = '5', b[6] = 0xC0;
        }
        unsigned char *d = img + d81ofs(40, 3);
        d[0] = 0, d[1] = 0xFF;
    } else {
        /* as CP/M 3's FORMAT: 18/0 says every sector is used */
        unsigned char *b = img + gcrofs(18, 0);
        b[0] = 1, b[1] = 5, b[2] = 0x41, b[3] = F->kind == 71 ? 0x81 : 0;
        pet(b + 0x90, name, 16);
        b[0xA0] = b[0xA1] = 0xA0;
        b[0xA2] = '6', b[0xA3] = '5', b[0xA4] = 0xA0;
        b[0xA5] = '2', b[0xA6] = 'A';
        b[0xA7] = b[0xA8] = b[0xA9] = b[0xAA] = 0xA0;
    }
    changed = 1;
}

/* a .d81 of ours: a "CP/M AREA" partition in the CBM directory */
static int ourd81(void)
{
    for (int t = 40, s = 3, n = 0; t == 40 && n < 40; n++) {
        const unsigned char *d = img + d81ofs(t, s);
        for (int e = 0; e < 8; e++)
            if ((d[32 * e + 2] & 7) == 5 && !memcmp(d + 32 * e + 5, "CP/M AREA", 9))
                return 1;
        t = d[0], s = d[1];
        if (s >= 40)
            break;
    }
    return 0;
}

static void usage(void)
{
    fputs("usage: cpmimg IMAGE [dir [PATTERN...]]\n"
          "       cpmimg IMAGE get [-t] PATTERN...\n"
          "       cpmimg IMAGE put [-t] [-u N] FILE[=NAME.EXT]...\n"
          "       cpmimg IMAGE era PATTERN...\n"
          "       cpmimg IMAGE format [-3] [NAME]\n"
          "IMAGE: .d81 (this CP/M's 1581 format, or C128 CP/M 3's: format -3),\n"
          ".d64 / .d71 (C128 CP/M 3's 1541 / 1571 formats).\n"
          "-t: text (LF <-> CR LF, ^Z at the end).\n"
          "PATTERN: NAME.EXT with * and ?, optionally u:NAME.EXT (user u).\n",
          stderr);
    exit(2);
}

int main(int argc, char **argv)
{
    if (argc < 2)
        usage();
    const char *path = argv[1], *cmd = argc > 2 ? argv[2] : "dir";
    int isformat = !strcmp(cmd, "format");
    const char *ext = strrchr(path, '.'), *fname = "CP/M";

    if (isformat) {
        int kind = ext && !strcmp(ext, ".d64") ? 64 : ext && !strcmp(ext, ".d71") ? 71
                 : ext && !strcmp(ext, ".d81") ? 81 : 0;
        if (!kind)
            die("%s: give the new image a .d64, .d71 or .d81 name", path);
        int a = 3;
        if (a < argc && !strcmp(argv[a], "-3")) {
            if (kind != 81)
                die("-3: only for a .d81 (CP/M 3's 1581 format)");
            kind = 83;
            a++;
        }
        fname = a < argc ? argv[a] : "CP/M";
        for (size_t i = 0; i < sizeof FMTS / sizeof FMTS[0]; i++)
            if (FMTS[i].kind == kind)
                F = &FMTS[i];
        imgsize = F->size;
        img = calloc(1, imgsize);
    } else {
        img = slurp(path, &imgsize);
        for (size_t i = 0; i < sizeof FMTS / sizeof FMTS[0] && !F; i++)
            if (imgsize == FMTS[i].size || imgsize == FMTS[i].size + FMTS[i].size / 256)
                F = &FMTS[i];               /* (with error bytes) */
        if (!F)
            die("%s: not a .d64, .d71 or .d81 image (%ld bytes)", path, imgsize);
        if (F->kind == 81 && !ourd81())
            F++;                            /* CP/M 3's 1581 format */
    }
    mapsectors();
    if (nsec * SECTOR / F->bls < F->dsm + 1)
        die("internal: %d sectors for %d blocks", nsec, F->dsm + 1);

    if (isformat) {
        format(fname);
        readdir();
    } else {
        readdir();
        int text = 0, user = 0, a = 3;
        for (; a < argc && argv[a][0] == '-' && argv[a][1]; a++) {
            if (!strcmp(argv[a], "-t"))
                text = 1;
            else if (!strcmp(argv[a], "-u") && a + 1 < argc) {
                char *end;
                user = (int)strtol(argv[++a], &end, 10);
                if (*end || user < 0 || user > 15)
                    die("-u: a user number, 0-15");
            } else
                usage();
        }
        int n = argc - a;
        char **rest = argv + a;
        if (!strcmp(cmd, "dir"))
            cmd_dir(n, rest);
        else if (!strcmp(cmd, "get") && n)
            cmd_get(n, rest, text);
        else if (!strcmp(cmd, "put") && n)
            cmd_put(n, rest, text, user);
        else if (!strcmp(cmd, "era") && n)
            cmd_era(n, rest);
        else
            usage();
    }
    if (changed) {
        writedir();
        FILE *f = fopen(path, "wb");
        if (!f || fwrite(img, 1, imgsize, f) != (size_t)imgsize || fclose(f))
            die("%s: %s", path, strerror(errno));
    }
    return 0;
}
