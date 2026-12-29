/* Runs a program one instruction at a time and prints where in it that was, each place once: steps PROGRAM [ARGUMENT]...
 *
 * linux.sh puts the functions found this way next to each other. The system loads a program in pieces of 64 KB when they
 * are first used, so a start that needs few of them is a faster one. The program's input is empty and its output is lost.
 * The copies it makes of itself are watched too, since each of them loads its pieces again.
 */
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <sys/ptrace.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>

#define FROM 0x200000ul /* where lld puts a program that isn't moved */
#define SPAN (64ul << 20)

static unsigned char seen[SPAN / 16];

int main(int n, char **a) {
    if (n < 2) return 2;
    pid_t p = fork();
    if (p < 0) return 1;
    if (!p) {
        int none = open("/dev/null", O_RDWR);
        for (int fd = 0; fd < 3; fd++) dup2(none, fd);
        if (none > 2) close(none);
        if (ptrace(PTRACE_TRACEME, 0, 0, 0)) _exit(126);
        execv(a[1], a + 1);
        _exit(127);
    }
    int s, first = 1;
    long left = 3000000;
    pid_t at;
    /* A start takes far fewer. This only ends a run that would go on for ever. waitpid says when nothing is left to watch. */
    for (; left && (at = waitpid(-1, &s, __WALL)) > 0; left--) {
        if (!WIFSTOPPED(s)) continue;
        /* Copies of the program that it makes itself count as well, but no other program that it or one of them becomes. */
        if (first && ptrace(PTRACE_SETOPTIONS, p, 0, PTRACE_O_EXITKILL | PTRACE_O_TRACEFORK | PTRACE_O_TRACEEXEC)) return 1;
        first = 0;
        int event = s >> 16, sig = WSTOPSIG(s);
        if (event == PTRACE_EVENT_EXEC) { ptrace(PTRACE_DETACH, at, 0, 0); continue; }
        struct user_regs_struct r;
        unsigned long place = ptrace(PTRACE_GETREGS, at, 0, &r) ? SPAN : r.rip - FROM;
        if (place < SPAN && !seen[place / 16]) { seen[place / 16] = 1; printf("%016llx\n", (unsigned long long)r.rip); }
        /* A copy starts with a SIGSTOP of its own, which isn't for it. */
        ptrace(PTRACE_SINGLESTEP, at, 0, sig == SIGTRAP || sig == SIGSTOP || event ? 0 : sig);
    }
    if (!left) fprintf(stderr, "steps: %s takes too many steps, so only its start counts\n", a[1]);
    /* Without a first stop it was never watched: it couldn't start, or the system doesn't allow this. */
    return first;
}
