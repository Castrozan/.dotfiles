#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

#include "choose_program.h"
#include "held_errors.h"
#include "replacement.h"

extern char **environ;

enum { USAGE_ERROR = 2 };

static volatile sig_atomic_t replacement_process = 0;

static void forward_signal(int signal_number) {
  if (replacement_process > 0)
    kill((pid_t)replacement_process, signal_number);
}

static void run_original(char **arguments) {
  arguments[0] = ORIGINAL_NAME;
  execv(ORIGINAL_PATH, arguments);
  perror(ORIGINAL_PATH);
  _exit(127);
}

static pid_t start_replacement(char **arguments, int errors[2]) {
  posix_spawn_file_actions_t actions;
  posix_spawn_file_actions_init(&actions);
  posix_spawn_file_actions_adddup2(&actions, errors[1], STDERR_FILENO);
  posix_spawn_file_actions_addclose(&actions, errors[1]);
  char *original_name = arguments[0];
  arguments[0] = REPLACEMENT_NAME;
  pid_t child;
  int failure =
      posix_spawn(&child, REPLACEMENT_PATH, &actions, NULL, arguments, environ);
  arguments[0] = original_name;
  posix_spawn_file_actions_destroy(&actions);
  return failure ? -1 : child;
}

static void handle_stop_signals(void (*handler)(int)) {
  signal(SIGTERM, handler);
  signal(SIGINT, handler);
  signal(SIGHUP, handler);
}

static int wait_for(pid_t child) {
  int status = 0;
  while (waitpid(child, &status, 0) < 0 && errno == EINTR)
    ;
  return status;
}

static int supervise(pid_t child, int errors, struct held_errors *held) {
  replacement_process = child;
  handle_stop_signals(forward_signal);
  relay_errors(errors, held);
  int status = wait_for(child);
  replacement_process = 0;
  handle_stop_signals(SIG_DFL);
  return status;
}

static int was_rejected(const struct held_errors *held, int status) {
  return held->length > 0 && WIFEXITED(status) &&
         WEXITSTATUS(status) == USAGE_ERROR;
}

static int has_crashed(int status) {
  if (!WIFSIGNALED(status))
    return 0;
  switch (WTERMSIG(status)) {
  case SIGABRT:
  case SIGBUS:
  case SIGILL:
  case SIGSEGV:
  case SIGSYS:
  case SIGTRAP:
    return 1;
  default:
    return 0;
  }
}

static int end_like_replacement(int status) {
  if (WIFSIGNALED(status)) {
    signal(WTERMSIG(status), SIG_DFL);
    raise(WTERMSIG(status));
  }
  return WEXITSTATUS(status);
}

int main(int argument_count, char **arguments) {
  int errors[2];
  if (belongs_to_original(argument_count, arguments) || pipe(errors) != 0)
    run_original(arguments);
  fcntl(errors[0], F_SETFD, FD_CLOEXEC);
  pid_t child = start_replacement(arguments, errors);
  if (child < 0)
    run_original(arguments);
  close(errors[1]);
  struct held_errors held = {.length = 0, .released = 0};
  int status = supervise(child, errors[0], &held);
  if (was_rejected(&held, status) || has_crashed(status))
    run_original(arguments);
  release_errors(&held);
  return end_like_replacement(status);
}
