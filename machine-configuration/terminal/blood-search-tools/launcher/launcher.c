#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include "tool.h"

extern char **environ;

enum { USAGE_ERROR = 2, HELD_ERROR_LIMIT = 4096 };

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

static void write_all(int descriptor, const char *bytes, size_t length) {
  while (length > 0) {
    ssize_t written = write(descriptor, bytes, length);
    if (written < 0 && errno == EINTR)
      continue;
    if (written <= 0)
      return;
    bytes += written;
    length -= (size_t)written;
  }
}

static int starts_with(const char *text, const char *prefix) {
  return strncmp(text, prefix, strlen(prefix)) == 0;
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

static int belongs_to_original(char **arguments) {
  const char *off = getenv("BLOOD_SHIM_OFF");
  if (off && strcmp(off, "1") == 0)
    return 1;
  for (char **argument = arguments + 1; *argument; argument++)
    if (asks_about_the_tool(*argument) || has_counted_repeat(*argument) ||
        runs_other_programs(*argument))
      return 1;
  return 0;
}

static int rejects_command_line(const char *message) {
  static const char *const rejections[] = {REJECTION_PREFIXES};
  for (size_t index = 0; index < sizeof rejections / sizeof *rejections;
       index++)
    if (starts_with(message, rejections[index]))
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

static size_t relay_errors(int source, char *held) {
  size_t held_length = 0;
  int holding = 1;
  char buffer[HELD_ERROR_LIMIT];
  for (;;) {
    ssize_t count = read(source, buffer, sizeof buffer);
    if (count < 0 && errno == EINTR)
      continue;
    if (count <= 0)
      return holding ? held_length : 0;
    if (holding && held_length + (size_t)count <= HELD_ERROR_LIMIT) {
      memcpy(held + held_length, buffer, (size_t)count);
      held_length += (size_t)count;
      held[held_length] = '\0';
      if (rejects_command_line(held))
        continue;
      write_all(STDERR_FILENO, held, held_length);
      holding = 0;
      continue;
    }
    if (holding)
      write_all(STDERR_FILENO, held, held_length);
    holding = 0;
    write_all(STDERR_FILENO, buffer, (size_t)count);
  }
}

static int wait_for(pid_t child) {
  int status = 0;
  while (waitpid(child, &status, 0) < 0 && errno == EINTR)
    ;
  blood_process = 0;
  return status;
}

int main(int argument_count, char **arguments) {
  if (argument_count < 1)
    return 127;
  int errors[2];
  if (belongs_to_original(arguments) || pipe(errors) != 0)
    run_original(arguments);
  fcntl(errors[0], F_SETFD, FD_CLOEXEC);

  pid_t child = start_blood(arguments, errors);
  if (child < 0)
    run_original(arguments);
  close(errors[1]);

  blood_process = child;
  signal(SIGTERM, forward_signal);
  signal(SIGINT, forward_signal);
  signal(SIGHUP, forward_signal);

  char held[HELD_ERROR_LIMIT + 1];
  size_t held_length = relay_errors(errors[0], held);
  int status = wait_for(child);
  signal(SIGTERM, SIG_DFL);
  signal(SIGINT, SIG_DFL);
  signal(SIGHUP, SIG_DFL);

  if (held_length > 0 && WIFEXITED(status) &&
      WEXITSTATUS(status) == USAGE_ERROR)
    run_original(arguments);
  write_all(STDERR_FILENO, held, held_length);
  if (WIFSIGNALED(status)) {
    signal(WTERMSIG(status), SIG_DFL);
    raise(WTERMSIG(status));
  }
  return WEXITSTATUS(status);
}
