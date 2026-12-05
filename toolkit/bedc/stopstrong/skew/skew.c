/* Clock-skew shim for the stop-strong bed (T4, 24 Nov 2026); a stand-in for libfaketime, which is not
 * installed on yardang (installing it would need a download).
 *
 * LD_PRELOAD=skew.so SKEW_OFFSET_S=<seconds> SKEW_RATE=<factor>
 *
 * The process sees every clock (REALTIME, MONOTONIC, BOOTTIME and their variants) as
 *     skewed = base + (real - base) * rate + offset
 * where base is the real reading at the process's first clock read. Absolute deadlines it hands back to
 * the kernel (clock_nanosleep TIMER_ABSTIME, sem_clockwait, sem_timedwait, pthread_cond_clockwait,
 * pthread_cond_timedwait) are mapped back to real time, and relative sleeps are divided by rate, so the
 * process lives consistently in a clock that is offset and runs `rate` times as fast as the host's.
 * pthread_cond_timedwait is mapped on CLOCK_MONOTONIC, which is what CPython configures for its
 * condition variables. Only the preloaded process is affected; children see the shim too unless
 * LD_PRELOAD is removed from their environment. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdlib.h>
#include <sys/time.h>
#include <time.h>

static int ready;
static double rate = 1.0;
static long long offset_ns;
static long long base_ns[16];
static int (*real_gettime)(clockid_t, struct timespec *);
static int (*real_nanosleep_clock)(clockid_t, int, const struct timespec *, struct timespec *);
static int (*real_nanosleep)(const struct timespec *, struct timespec *);
static int (*real_sem_clockwait)(sem_t *, clockid_t, const struct timespec *);
static int (*real_sem_timedwait)(sem_t *, const struct timespec *);
static int (*real_cond_clockwait)(pthread_cond_t *, pthread_mutex_t *, clockid_t, const struct timespec *);
static int (*real_cond_timedwait)(pthread_cond_t *, pthread_mutex_t *, const struct timespec *);

static long long ns(const struct timespec *t) { return (long long)t->tv_sec * 1000000000LL + t->tv_nsec; }
static struct timespec ts(long long v) {
    struct timespec t; t.tv_sec = v / 1000000000LL; t.tv_nsec = v % 1000000000LL;
    if (t.tv_nsec < 0) { t.tv_nsec += 1000000000LL; t.tv_sec -= 1; }
    return t;
}
static int skewable(clockid_t c) { return c == CLOCK_REALTIME || c == CLOCK_MONOTONIC || c == CLOCK_MONOTONIC_RAW ||
                                          c == CLOCK_REALTIME_COARSE || c == CLOCK_MONOTONIC_COARSE || c == CLOCK_BOOTTIME; }

static void setup(void) {
    if (ready) return;
    real_gettime = dlsym(RTLD_NEXT, "clock_gettime");
    real_nanosleep_clock = dlsym(RTLD_NEXT, "clock_nanosleep");
    real_nanosleep = dlsym(RTLD_NEXT, "nanosleep");
    real_sem_clockwait = dlsym(RTLD_NEXT, "sem_clockwait");
    real_sem_timedwait = dlsym(RTLD_NEXT, "sem_timedwait");
    real_cond_clockwait = dlsym(RTLD_NEXT, "pthread_cond_clockwait");
    real_cond_timedwait = dlsym(RTLD_NEXT, "pthread_cond_timedwait");
    const char *r = getenv("SKEW_RATE"), *o = getenv("SKEW_OFFSET_S");
    if (r) rate = atof(r);
    if (rate <= 0) rate = 1.0;
    if (o) offset_ns = (long long)(atof(o) * 1e9);
    clockid_t ids[] = {CLOCK_REALTIME, CLOCK_MONOTONIC, CLOCK_MONOTONIC_RAW, CLOCK_REALTIME_COARSE,
                       CLOCK_MONOTONIC_COARSE, CLOCK_BOOTTIME};
    for (unsigned i = 0; i < sizeof ids / sizeof ids[0]; i++) {
        struct timespec t; real_gettime(ids[i], &t); base_ns[ids[i]] = ns(&t);
    }
    ready = 1;
}
static long long to_skew(clockid_t c, long long real) { return base_ns[c] + (long long)((real - base_ns[c]) * rate) + offset_ns; }
static long long to_real(clockid_t c, long long sk) { return base_ns[c] + (long long)((sk - offset_ns - base_ns[c]) / rate); }

int clock_gettime(clockid_t c, struct timespec *t) {
    setup();
    int rc = real_gettime(c, t);
    if (rc == 0 && skewable(c)) *t = ts(to_skew(c, ns(t)));
    return rc;
}
int gettimeofday(struct timeval *tv, void *tz) {
    (void)tz; struct timespec t; clock_gettime(CLOCK_REALTIME, &t);
    if (tv) { tv->tv_sec = t.tv_sec; tv->tv_usec = t.tv_nsec / 1000; }
    return 0;
}
time_t time(time_t *out) { struct timespec t; clock_gettime(CLOCK_REALTIME, &t); if (out) *out = t.tv_sec; return t.tv_sec; }

int clock_nanosleep(clockid_t c, int flags, const struct timespec *req, struct timespec *rem) {
    setup();
    if (!skewable(c)) return real_nanosleep_clock(c, flags, req, rem);
    struct timespec r = (flags & TIMER_ABSTIME) ? ts(to_real(c, ns(req))) : ts((long long)(ns(req) / rate));
    return real_nanosleep_clock(c, flags, &r, rem);
}
int nanosleep(const struct timespec *req, struct timespec *rem) {
    setup(); struct timespec r = ts((long long)(ns(req) / rate)); return real_nanosleep(&r, rem);
}
int sem_clockwait(sem_t *s, clockid_t c, const struct timespec *abs) {
    setup(); if (!skewable(c)) return real_sem_clockwait(s, c, abs);
    struct timespec r = ts(to_real(c, ns(abs))); return real_sem_clockwait(s, c, &r);
}
int sem_timedwait(sem_t *s, const struct timespec *abs) {
    setup(); struct timespec r = ts(to_real(CLOCK_REALTIME, ns(abs))); return real_sem_timedwait(s, &r);
}
int pthread_cond_clockwait(pthread_cond_t *cv, pthread_mutex_t *m, clockid_t c, const struct timespec *abs) {
    setup(); if (!skewable(c)) return real_cond_clockwait(cv, m, c, abs);
    struct timespec r = ts(to_real(c, ns(abs))); return real_cond_clockwait(cv, m, c, &r);
}
int pthread_cond_timedwait(pthread_cond_t *cv, pthread_mutex_t *m, const struct timespec *abs) {
    setup(); struct timespec r = ts(to_real(CLOCK_MONOTONIC, ns(abs))); return real_cond_timedwait(cv, m, &r);
}
