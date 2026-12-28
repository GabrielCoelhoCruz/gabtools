/* Runs a program one instruction at a time and prints where in it that was, each place once: steps PROGRAM [ARGUMENT]...
 *
 * linux.sh puts the functions found this way next to each other. The system loads a program in pieces of 64 KB when they
 * are first used, so a start that needs few of them is a faster one. The program's input is empty and its output is lost.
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
        if (ptrace(PTRACE_TRACEME, 0, 0, 0)) _exit(126);
        execv(a[1], a + 1);
        _exit(127);
    }
    int s, first = 1;
    /* A start takes far fewer. This only ends a run that would go on for ever. */
    for (long left = 3000000; left && waitpid(p, &s, 0) == p && WIFSTOPPED(s); left--) {
        if (first && ptrace(PTRACE_SETOPTIONS, p, 0, PTRACE_O_EXITKILL)) return 1;
        first = 0;
        struct user_regs_struct r;
        if (ptrace(PTRACE_GETREGS, p, 0, &r)) return 1;
        unsigned long at = r.rip - FROM;
        if (at < SPAN && !seen[at / 16]) { seen[at / 16] = 1; printf("%016llx\n", (unsigned long long)r.rip); }
        int sig = WSTOPSIG(s);
        if (ptrace(PTRACE_SINGLESTEP, p, 0, sig == SIGTRAP ? 0 : sig)) return 1;
    }
    /* Without a first stop it was never watched: it couldn't start, or the system doesn't allow this. */
    return first;
}
