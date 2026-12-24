/* Memory, copying and opening files for the static Linux build, in place of musl's.
 *
 * musl's malloc has one lock, so threads that allocate wait for each other. Here every thread cuts small blocks from
 * room of its own and keeps what it frees in lists by size. Lists that grow long go to a shared shelf, where a thread
 * with an empty list looks first. The first thread starts with room inside the program, so a short run asks the
 * system for nothing. Large blocks come from the system, in 2 MB pages where it has them.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <immintrin.h>
#include <stddef.h>
#include <stdint.h>
#include <fcntl.h>
#include <stdarg.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

typedef unsigned long word;
typedef unsigned char byte;

#define LARGE (1ul << 20)      /* from here on, blocks come from the system */
#define CHUNK (1ul << 20)      /* what a thread takes at a time */
#define PAGE 4096ul
#define HUGE (2ul << 20)
#define CLASSES 80
#define LIKELY(x) __builtin_expect(!!(x), 1)

/* In front of every block. `pages` is where a large one's mapping starts, else null. */
struct head { word size; byte *pages; };
struct idle { struct idle *next; struct idle *chain; };
struct list { struct idle *first; word bytes; };

static byte room[256 << 10] __attribute__((aligned(4096)));
static byte *room_next = room;
static int room_taken;

static __thread byte *next, *end;
static __thread struct list mine[CLASSES];

static struct { int lock; struct idle *chains; } shelf[CLASSES];

/* 16-byte steps to 512, then quarters of a power of two. */
static inline word class_of(word n, word *size) {
    if (LIKELY(n <= 512)) {
        word k = n ? (n + 15) / 16 : 1;
        *size = k * 16;
        return k;
    }
    word top = 63 - (word)__builtin_clzl(n - 1), quarter = 1ul << (top - 2), k = (n - 1 - (1ul << top)) >> (top - 2);
    *size = (1ul << top) + (k + 1) * quarter;
    return 33 + (top - 9) * 4 + k;
}

static void lock(int *l) { while (__atomic_exchange_n(l, 1, __ATOMIC_ACQUIRE)) while (__atomic_load_n(l, __ATOMIC_RELAXED)) _mm_pause(); }
static void unlock(int *l) { __atomic_store_n(l, 0, __ATOMIC_RELEASE); }

static byte *map(word n) {
    byte *p = mmap(0, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    return p == MAP_FAILED ? 0 : p;
}

/* A mapping that starts on a 2 MB line, so that all of it can be large pages. */
static byte *map_huge(word n) {
    byte *q = map(n + HUGE), *p = (byte *)(((word)q + HUGE - 1) & ~(HUGE - 1));
    if (!q) return 0;
    if (p > q) munmap(q, p - q);
    if (q + HUGE > p) munmap(p + n, q + HUGE - p);
    madvise(p, n, MADV_HUGEPAGE);
    return p;
}

static void *large(word n, word align) {
    if (n > PTRDIFF_MAX - HUGE * 2 - align) { errno = ENOMEM; return 0; }
    word gap = align > 64 ? align : 64, all = (n + gap + PAGE - 1) & ~(PAGE - 1);
    byte *p = all >= HUGE * 2 ? map_huge(all) : map(all);
    if (!p) return 0;
    struct head *h = (struct head *)(p + gap) - 1;
    h->size = all - gap;
    h->pages = p;
    return h + 1;
}

/* A new block. `fresh` says whether it holds nothing but zeros. */
static __attribute__((noinline)) void *cut(word k, word size, int *fresh) {
    if (__atomic_load_n(&shelf[k].chains, __ATOMIC_RELAXED)) {
        lock(&shelf[k].lock);
        struct idle *c = shelf[k].chains;
        if (c) shelf[k].chains = c->chain;
        unlock(&shelf[k].lock);
        if (c) {
            word n = 0;
            for (struct idle *i = c->next; i; i = i->next) n += size;
            mine[k].first = c->next;
            mine[k].bytes = n;
            *fresh = 0;
            return c;
        }
    }
    word need = size + sizeof(struct head);
    if ((word)(end - next) < need) {
        if (!room_taken && !__atomic_exchange_n(&room_taken, 1, __ATOMIC_ACQ_REL) && need <= sizeof room) {
            next = room_next;
            end = room + sizeof room;
        } else {
            /* Too large to share a chunk: what is left of the present one stays in use. */
            int alone = need > CHUNK / 4;
            word n = alone ? (need + PAGE - 1) & ~(PAGE - 1) : CHUNK;
            byte *p = map(n);
            if (!p) return 0;
            if (alone) {
                struct head *h = (struct head *)p;
                h->size = size;
                h->pages = 0;
                *fresh = 1;
                return h + 1;
            }
            next = p;
            end = p + n;
        }
    }
    struct head *h = (struct head *)next;
    next += need;
    h->size = size;
    h->pages = 0;
    *fresh = 1;
    return h + 1;
}

static inline void *take(word n, int *fresh) {
    if (__builtin_expect(n > LARGE, 0)) { *fresh = 1; return large(n, 16); }
    word size, k = class_of(n, &size);
    struct idle *i = mine[k].first;
    if (LIKELY(i != 0)) {
        mine[k].first = i->next;
        mine[k].bytes -= size;
        *fresh = 0;
        return i;
    }
    return cut(k, size, fresh);
}

void *malloc(word n) { int f; return take(n, &f); }

void free(void *p) {
    if (!p) return;
    struct head *h = (struct head *)p - 1;
    if (__builtin_expect(h->pages != 0, 0)) { int e = errno; munmap(h->pages, (byte *)p - h->pages + h->size); errno = e; return; }
    word size, k = class_of(h->size, &size);
    struct idle *i = p;
    i->next = mine[k].first;
    mine[k].first = i;
    mine[k].bytes += size;
    if (__builtin_expect(mine[k].bytes > (size > 32768 ? size * 4 : 262144), 0)) {
        lock(&shelf[k].lock);
        i->chain = shelf[k].chains;
        __atomic_store_n(&shelf[k].chains, i, __ATOMIC_RELAXED);
        unlock(&shelf[k].lock);
        mine[k].first = 0;
        mine[k].bytes = 0;
    }
}

void *memset(void *to, int value, word n);

void *calloc(word a, word b) {
    word n;
    int fresh;
    if (__builtin_mul_overflow(a, b, &n)) { errno = ENOMEM; return 0; }
    void *p = take(n, &fresh);
    if (p && !fresh) memset(p, 0, n);
    return p;
}

void *memcpy(void *restrict to, const void *restrict from, word n);

void *realloc(void *p, word n) {
    if (!p) return malloc(n);
    struct head *h = (struct head *)p - 1;
    if (n <= h->size && (n > h->size / 4 || h->size < 4096)) return p;
    if (h->pages && n > LARGE && n < PTRDIFF_MAX - HUGE) {
        word gap = (byte *)p - h->pages, all = (n + gap + PAGE - 1) & ~(PAGE - 1);
        byte *q = mremap(h->pages, gap + h->size, all, MREMAP_MAYMOVE);
        if (q == MAP_FAILED) return 0;
        h = (struct head *)(q + gap) - 1;
        h->size = all - gap;
        h->pages = q;
        return h + 1;
    }
    void *q = malloc(n);
    if (!q) return 0;
    memcpy(q, p, n < h->size ? n : h->size);
    free(p);
    return q;
}

void *memalign(word align, word n) {
    if (align <= 16) return malloc(n);
    if (align & (align - 1)) { errno = EINVAL; return 0; }
    /* A mapping of its own is on a page, so any alignment up to that holds. */
    if (align <= PAGE) return large(n, align);
    errno = EINVAL;
    return 0;
}
void *aligned_alloc(word align, word n) { return memalign(align, n); }
int posix_memalign(void **out, word align, word n) {
    int e = errno;
    void *p = memalign(align, n);
    int r = p ? 0 : errno;
    errno = e;
    if (p) *out = p;
    return r;
}
word malloc_usable_size(void *p) { return p ? ((struct head *)p - 1)->size : 0; }

/* The names under which musl itself allocates, for example when the program ends. Without them it starts its own. */
void *__libc_malloc(word n) { return malloc(n); }
void *__libc_calloc(word a, word b) { return calloc(a, b); }
void *__libc_realloc(void *p, word n) { return realloc(p, n); }
void __libc_free(void *p) { free(p); }

/* Copying. Short texts are most of the calls: everything is read before anything is written, and the first and last
 * piece overlap in the middle, so a few cases cover all lengths. */
#define L32(p) _mm256_loadu_si256((const __m256i *)(p))
#define S32(p, v) _mm256_storeu_si256((__m256i *)(p), v)
typedef uint64_t u64a __attribute__((aligned(1), may_alias));
typedef uint32_t u32a __attribute__((aligned(1), may_alias));
typedef uint16_t u16a __attribute__((aligned(1), may_alias));

static inline __attribute__((always_inline)) void copy_short(byte *t, const byte *f, word n) {
    if (n >= 32) {
        if (n <= 64) { __m256i a = L32(f), b = L32(f + n - 32); S32(t, a); S32(t + n - 32, b); return; }
        __m256i a = L32(f), b = L32(f + 32), c = L32(f + n - 64), d = L32(f + n - 32);
        S32(t, a); S32(t + 32, b); S32(t + n - 64, c); S32(t + n - 32, d);
    } else if (n >= 16) {
        __m128i a = _mm_loadu_si128((const __m128i *)f), b = _mm_loadu_si128((const __m128i *)(f + n - 16));
        _mm_storeu_si128((__m128i *)t, a); _mm_storeu_si128((__m128i *)(t + n - 16), b);
    } else if (n >= 8) { u64a *x = (u64a *)t; uint64_t a = *(const u64a *)f, b = *(const u64a *)(f + n - 8); *x = a; *(u64a *)(t + n - 8) = b; }
    else if (n >= 4) { uint32_t a = *(const u32a *)f, b = *(const u32a *)(f + n - 4); *(u32a *)t = a; *(u32a *)(t + n - 4) = b; }
    else if (n >= 2) { uint16_t a = *(const u16a *)f, b = *(const u16a *)(f + n - 2); *(u16a *)t = a; *(u16a *)(t + n - 2) = b; }
    else if (n) *t = *f;
}

static void copy_up(byte *t, const byte *f, word n) {
    __m256i a = L32(f + n - 128), b = L32(f + n - 96), c = L32(f + n - 64), d = L32(f + n - 32);
    byte *e = t + n;
    for (; n > 128; n -= 128, t += 128, f += 128) {
        __m256i w = L32(f), x = L32(f + 32), y = L32(f + 64), z = L32(f + 96);
        S32(t, w); S32(t + 32, x); S32(t + 64, y); S32(t + 96, z);
    }
    S32(e - 128, a); S32(e - 96, b); S32(e - 64, c); S32(e - 32, d);
}

static void copy_down(byte *t, const byte *f, word n) {
    __m256i a = L32(f), b = L32(f + 32), c = L32(f + 64), d = L32(f + 96);
    for (; n > 128; n -= 128) {
        __m256i w = L32(f + n - 128), x = L32(f + n - 96), y = L32(f + n - 64), z = L32(f + n - 32);
        S32(t + n - 32, z); S32(t + n - 64, y); S32(t + n - 96, x); S32(t + n - 128, w);
    }
    S32(t, a); S32(t + 32, b); S32(t + 64, c); S32(t + 96, d);
}

void *memcpy(void *restrict t, const void *restrict f, word n) {
    if (LIKELY(n <= 128)) copy_short(t, f, n); else copy_up(t, f, n);
    return t;
}
void *memmove(void *t, const void *f, word n) {
    if (LIKELY(n <= 128)) copy_short(t, f, n);
    else if ((word)t - (word)f >= n) copy_up(t, f, n);
    else copy_down(t, f, n);
    return t;
}

/* musl follows every open with a second call that repeats O_CLOEXEC, for kernels from before 2007. */
int open(const char *path, int flags, ...) {
    va_list rest;
    va_start(rest, flags);
    int mode = (flags & O_CREAT) || (flags & O_TMPFILE) == O_TMPFILE ? va_arg(rest, int) : 0;
    va_end(rest);
    long r = syscall(SYS_openat, AT_FDCWD, path, flags | O_LARGEFILE, mode);
    return (int)r;
}
