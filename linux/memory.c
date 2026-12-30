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
#include <string.h>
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
static int room_taken;

static __thread byte *next, *end;
static __thread struct list mine[CLASSES];

static struct { int lock; struct idle *chains; } shelf[CLASSES];

/* Blocks come in 76 sizes: every multiple of 16 up to 512, then four to each doubling. All counting is in units of 16 bytes,
 * from the last unit that is needed: dropping its low bits and adding one rounds up. */
static inline word class_of(word n, word *size) {
    word last = (n - (n != 0)) / 16;
    if (LIKELY(last < 32)) { *size = (last + 1) * 16; return last; }
    word drop = 61 - __builtin_clzl(last), kept = last >> drop;  /* kept is 4 to 7 */
    *size = (kept + 1) << drop << 4;
    return 16 + drop * 4 + kept;
}

/* How many bytes of one size a thread keeps before `free` puts the list on the shelf. */
static inline word most(word size) { return size > 32768 ? size * 4 : 262144; }

static void lock(int *held) {
    for (int turns = 1; __atomic_load_n(held, __ATOMIC_RELAXED) || __atomic_exchange_n(held, 1, __ATOMIC_ACQUIRE); turns++) {
        if (turns % 128) { _mm_pause(); continue; }
        /* Whoever has it may be off the processor, so let another thread run. */
        long r = SYS_sched_yield;
        __asm__ volatile("syscall" : "+a"(r) : : "rcx", "r11", "memory");
    }
}
static void unlock(int *held) { __atomic_store_n(held, 0, __ATOMIC_RELEASE); }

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

/* A list from the shelf, without its first block, which is the result. */
static struct idle *unshelve(word class, word size) {
    if (!__atomic_load_n(&shelf[class].chains, __ATOMIC_RELAXED)) return 0;
    lock(&shelf[class].lock);
    struct idle *got = shelf[class].chains;
    if (got) __atomic_store_n(&shelf[class].chains, got->chain, __ATOMIC_RELAXED);
    unlock(&shelf[class].lock);
    if (!got) return 0;
    mine[class].first = got->next;
    /* `free` shelves a list with the first block that is too much, so every one is that long and none has to be counted. */
    mine[class].bytes = most(size) / size * size;
    return got;
}

/* A block for a thread that has none of this size: from the shelf, else new. */
static __attribute__((noinline)) void *cut(word class, word size, int *fresh) {
    struct idle *used = unshelve(class, size);
    *fresh = !used;
    if (used) return used;
    word need = sizeof(struct head) + size;
    if (!end && !__atomic_exchange_n(&room_taken, 1, __ATOMIC_RELAXED)) { next = room; end = room + sizeof room; }
    byte *at = next;
    if (need <= (word)(end - next)) next += need;
    else if (need > CHUNK / 4) {
        /* What is left of the thread's piece stays for smaller blocks. */
        if (!(at = map((need + PAGE - 1) & ~(PAGE - 1)))) return 0;
    } else {
        if (!(at = map(CHUNK))) return 0;
        next = at + need;
        end = at + CHUNK;
    }
    struct head *h = (struct head *)at;
    h->size = size;  /* `pages` is null already */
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
    if (__builtin_expect(mine[k].bytes > most(size), 0)) {
        lock(&shelf[k].lock);
        i->chain = shelf[k].chains;
        __atomic_store_n(&shelf[k].chains, i, __ATOMIC_RELAXED);
        unlock(&shelf[k].lock);
        mine[k].first = 0;
        mine[k].bytes = 0;
    }
}

void *calloc(word a, word b) {
    word n;
    int zero;
    if (__builtin_mul_overflow(a, b, &n)) { errno = ENOMEM; return 0; }
    void *p = take(n, &zero);
    return !p || zero ? p : memset(p, 0, n);
}

/* Gives a large block's mapping another length. The kernel moves pages, not bytes. */
static void *resize(struct head *h, word n) {
    byte *was = h->pages;
    word gap = (byte *)(h + 1) - was;
    if (n > PTRDIFF_MAX - gap - PAGE) { errno = ENOMEM; return 0; }
    word all = (gap + n + PAGE - 1) & ~(PAGE - 1);
    byte *now = mremap(was, gap + h->size, all, MREMAP_MAYMOVE);
    if (now == MAP_FAILED) return 0;
    h = (struct head *)(now + gap) - 1;
    h->pages = now;
    h->size = all - gap;
    return h + 1;
}

void *realloc(void *p, word n) {
    if (!p) return malloc(n);
    struct head *h = (struct head *)p - 1;
    word holds = h->size;
    if (n <= holds && (holds <= PAGE || n >= holds / 4)) return p;
    if (h->pages && n > LARGE) return resize(h, n);
    void *q = malloc(n);
    if (!q) return 0;
    memcpy(q, p, n < holds ? n : holds);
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

/* Copying. Up to 256 bytes, everything is read before anything is written, so an overlap does no harm. Two reads that
 * may cover some bytes twice, one from each end, do for all lengths between two powers of two. */
typedef uint16_t two __attribute__((aligned(1), may_alias));
typedef uint32_t four __attribute__((aligned(1), may_alias));
typedef uint64_t eight __attribute__((aligned(1), may_alias));
typedef __m128i_u sixteen;
typedef __m256i_u wide;
#define ENDS(type) do { type a = *(const type *)f, z = *(const type *)(f + n - sizeof(type)); \
    *(type *)t = a; *(type *)(t + n - sizeof(type)) = z; return to; } while (0)

/* 128 bytes at once. */
struct four_wide { __m256i a, b, c, d; };
static inline __attribute__((always_inline)) struct four_wide get(const byte *p) {
    const wide *w = (const wide *)p;
    return (struct four_wide){ w[0], w[1], w[2], w[3] };
}
static inline __attribute__((always_inline)) void put(byte *p, struct four_wide v) {
    wide *w = (wide *)p;
    w[0] = v.a; w[1] = v.b; w[2] = v.c; w[3] = v.d;
}

/* More than 256 bytes. Both ends are read first and written last. Between them it goes in steps of 128 bytes, written to
 * multiples of 32, and away from the part of `f` that is still to be read. */
static __attribute__((noinline)) void *copy_long(void *to, const void *from, word n) {
    byte *t = to;
    const byte *f = from;
    struct four_wide first = get(f), last = get(f + n - 128);
    if ((word)(t - f) >= n) {
        for (word i = 32 - ((word)t & 31); i < n - 128; i += 128) put(t + i, get(f + i));
    } else {
        for (word i = n - ((word)(t + n) & 31); i > 128; i -= 128) put(t + i - 128, get(f + i - 128));
    }
    put(t, first);
    put(t + n - 128, last);
    return to;
}

void *memmove(void *to, const void *from, word n) {
    byte *t = to;
    const byte *f = from;
    if (n <= 16) {
        if (n >= 8) ENDS(eight);
        if (n >= 4) ENDS(four);
        if (n >= 2) ENDS(two);
        if (n) *t = *f;
        return to;
    }
    if (n <= 32) ENDS(sixteen);
    if (n <= 64) ENDS(wide);
    if (LIKELY(n <= 128)) {
        const wide *w = (const wide *)f, *e = (const wide *)(f + n);
        __m256i a = w[0], b = w[1], y = e[-2], z = e[-1];
        wide *v = (wide *)t, *u = (wide *)(t + n);
        v[0] = a; v[1] = b; u[-2] = y; u[-1] = z;
        return to;
    }
    if (n <= 256) {
        struct four_wide a = get(f), z = get(f + n - 128);
        put(t, a);
        put(t + n - 128, z);
        return to;
    }
    __attribute__((musttail)) return copy_long(to, from, n);
}
void *memcpy(void *to, const void *from, word n) __attribute__((alias("memmove")));

/* musl follows every open with a second call that repeats O_CLOEXEC, for kernels from before 2007. */
int open(const char *path, int flags, ...) {
    va_list rest;
    va_start(rest, flags);
    int mode = (flags & O_CREAT) || (flags & O_TMPFILE) == O_TMPFILE ? va_arg(rest, int) : 0;
    va_end(rest);
    long r = syscall(SYS_openat, AT_FDCWD, path, flags | O_LARGEFILE, mode);
    return (int)r;
}
