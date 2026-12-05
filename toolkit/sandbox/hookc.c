/* hookc: minimal per-call client for the resident hook daemon (toolkit/sandbox/hookd.py). Opt-in.

   hookc <unix-socket> [mode]     event on stdin; the daemon's stdout/stderr/exit code are replayed exactly.

   Request frame:  "<mode>\n<len>\n" + <len> bytes of stdin.
   Reply frame:    "<code> <outlen> <errlen>\n" + out + err.

   Any failure (no daemon, short read, bad frame) fails the same way hook_entry.py does when it cannot run:
   post-tool modes print "{}" and exit 0 (advisory text only); adapter modes write a deny line to stderr and exit 1;
   the Codex mode (no mode or "codex") prints a PreToolUse deny and exits 0, because Codex lets a call through when
   its hook crashes. Build: cc -O2 -static -o hookc hookc.c  (falls back to dynamic if static libc is absent). */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

static const char *mode = "";

static int fail_closed(const char *why) {
    if (!strcmp(mode, "codex-post") || !strcmp(mode, "opencode-post")) {
        fputs("{}\n", stdout);
        return 0;
    }
    if (mode[0] && strcmp(mode, "codex")) {
        fprintf(stderr, "DENY by the deciding layer, rule 1: hook.failure (%s).\n", why);
        return 1;
    }
    printf("{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"permissionDecision\": \"deny\", "
           "\"permissionDecisionReason\": \"DENY by the deciding layer, rule 1: hook.failure (%s). Retry later.\"}}\n", why);
    return 0;
}

static int write_all(int fd, const char *p, size_t n) {
    while (n) {
        ssize_t w = write(fd, p, n);
        if (w < 0) { if (errno == EINTR) continue; return -1; }
        p += w; n -= (size_t)w;
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) return fail_closed("HookdUsage");
    if (argc > 2) mode = argv[2];
    size_t cap = 65536, len = 0;
    char *in = malloc(cap);
    if (!in) return fail_closed("HookdMemory");
    for (;;) {
        if (len == cap) { cap *= 2; char *t = realloc(in, cap); if (!t) return fail_closed("HookdMemory"); in = t; }
        ssize_t r = read(0, in + len, cap - len);
        if (r < 0) { if (errno == EINTR) continue; return fail_closed("HookdStdin"); }
        if (r == 0) break;
        len += (size_t)r;
    }
    int s = socket(AF_UNIX, SOCK_STREAM, 0);
    if (s < 0) return fail_closed("HookdSocket");
    struct sockaddr_un a;
    memset(&a, 0, sizeof a);
    a.sun_family = AF_UNIX;
    if (strlen(argv[1]) >= sizeof a.sun_path) return fail_closed("HookdPath");
    strcpy(a.sun_path, argv[1]);
    if (connect(s, (struct sockaddr *)&a, sizeof a) < 0) return fail_closed("HookdUnavailable");
    char head[256];
    int hn = snprintf(head, sizeof head, "%s\n%zu\n", mode, len);
    if (hn <= 0 || write_all(s, head, (size_t)hn) || write_all(s, in, len)) return fail_closed("HookdSend");
    shutdown(s, SHUT_WR);
    size_t rcap = 65536, rlen = 0;
    char *buf = malloc(rcap);
    if (!buf) return fail_closed("HookdMemory");
    for (;;) {
        if (rlen == rcap) { rcap *= 2; char *t = realloc(buf, rcap); if (!t) return fail_closed("HookdMemory"); buf = t; }
        ssize_t r = read(s, buf + rlen, rcap - rlen);
        if (r < 0) { if (errno == EINTR) continue; return fail_closed("HookdRecv"); }
        if (r == 0) break;
        rlen += (size_t)r;
    }
    close(s);
    char *nl = memchr(buf, '\n', rlen);
    if (!nl) return fail_closed("HookdFrame");
    *nl = 0;
    int code; size_t on, en;
    if (sscanf(buf, "%d %zu %zu", &code, &on, &en) != 3) return fail_closed("HookdFrame");
    char *body = nl + 1;
    if ((size_t)(buf + rlen - body) != on + en) return fail_closed("HookdFrame");
    if (write_all(1, body, on) || write_all(2, body + on, en)) return code ? code : 0;
    return code;
}
