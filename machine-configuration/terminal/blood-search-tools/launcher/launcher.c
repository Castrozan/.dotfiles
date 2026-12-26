#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include "held_errors.h"
#include "tool.h"

extern char **environ;

enum { USAGE_ERROR = 2 };

static volatile sig_atomic_t blood_process = 0;

static void forward_signal(int signal_number) {
  if (blood_process > 0)
    kill((pid_t)blood_process, signal_number);
}

static void run_original(char **arguments) {
  arguments[0] = ORIGINAL_NAME;
  execv(ORIGINAL_PATH, arguments);
  perror(ORIGINAL_PATH);
  _exit(127);
}

static int asks_about_the_tool(const char *argument) {
  return strcmp(argument, "-h") == 0 || strcmp(argument, "--help") == 0 ||
         strcmp(argument, "-V") == 0 || strcmp(argument, "--version") == 0;
}

static int has_counted_repeat(const char *argument) {
  for (const char *brace = strchr(argument, '{'); brace;
       brace = strchr(brace + 1, '{'))
    if ((brace[1] >= '0' && brace[1] <= '9') || brace[1] == ',')
      return 1;
  return 0;
}

static int runs_other_programs(const char *argument) {
  if (starts_with(argument, "--"))
    return starts_with(argument, PROGRAM_RUNNING_LONG_OPTION);
  return argument[0] == '-' &&
         strpbrk(argument, PROGRAM_RUNNING_SHORT_OPTIONS) != NULL;
}

static int is_switched_off(void) {
  const char *off = getenv("BLOOD_SHIM_OFF");
  return off && strcmp(off, "1") == 0;
}

static int needs_original(const char *argument) {
  return asks_about_the_tool(argument) || has_counted_repeat(argument) ||
         runs_other_programs(argument);
}

static int belongs_to_original(char **arguments) {
  if (is_switched_off())
    return 1;
  for (char **argument = arguments + 1; *argument; argument++)
    if (needs_original(*argument))
      return 1;
  return 0;
}

static pid_t start_blood(char **arguments, int errors[2]) {
  posix_spawn_file_actions_t actions;
  posix_spawn_file_actions_init(&actions);
  posix_spawn_file_actions_adddup2(&actions, errors[1], STDERR_FILENO);
  posix_spawn_file_actions_addclose(&actions, errors[1]);
  char *original_name = arguments[0];
  arguments[0] = BLOOD_NAME;
  pid_t child;
  int failure =
      posix_spawn(&child, BLOOD_PATH, &actions, NULL, arguments, environ);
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
  blood_process = child;
  handle_stop_signals(forward_signal);
  relay_errors(errors, held);
  int status = wait_for(child);
  blood_process = 0;
  handle_stop_signals(SIG_DFL);
  return status;
}

static int was_rejected(const struct held_errors *held, int status) {
  return held->length > 0 && WIFEXITED(status) &&
         WEXITSTATUS(status) == USAGE_ERROR;
}

static int end_like_blood(int status) {
  if (WIFSIGNALED(status)) {
    signal(WTERMSIG(status), SIG_DFL);
    raise(WTERMSIG(status));
  }
  return WEXITSTATUS(status);
}

int main(int argument_count, char **arguments) {
  (void)argument_count;
  int errors[2];
  if (belongs_to_original(arguments) || pipe(errors) != 0)
    run_original(arguments);
  fcntl(errors[0], F_SETFD, FD_CLOEXEC);

  pid_t child = start_blood(arguments, errors);
  if (child < 0)
    run_original(arguments);
  close(errors[1]);

  struct held_errors held = {.length = 0, .released = 0};
  int status = supervise(child, errors[0], &held);
  if (was_rejected(&held, status))
    run_original(arguments);
  release_errors(&held);
  return end_like_blood(status);
}
