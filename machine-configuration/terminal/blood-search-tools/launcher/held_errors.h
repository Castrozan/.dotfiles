#ifndef HELD_ERRORS_H
#define HELD_ERRORS_H

#include <errno.h>
#include <string.h>
#include <unistd.h>

#include "tool.h"

enum { HELD_ERROR_LIMIT = 4096 };

struct held_errors {
  char text[HELD_ERROR_LIMIT + 1];
  size_t length;
  int released;
};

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

static int rejects_command_line(const char *message) {
  static const char *const rejections[] = {REJECTION_PREFIXES};
  for (size_t index = 0; index < sizeof rejections / sizeof *rejections;
       index++)
    if (starts_with(message, rejections[index]))
      return 1;
  return 0;
}

static ssize_t read_chunk(int source, char *chunk) {
  ssize_t count;
  do
    count = read(source, chunk, HELD_ERROR_LIMIT);
  while (count < 0 && errno == EINTR);
  return count;
}

static void release_errors(struct held_errors *held) {
  write_all(STDERR_FILENO, held->text, held->length);
  held->length = 0;
  held->released = 1;
}

static void hold_or_print(struct held_errors *held, const char *chunk,
                          size_t count) {
  if (held->released || held->length + count > HELD_ERROR_LIMIT) {
    release_errors(held);
    write_all(STDERR_FILENO, chunk, count);
    return;
  }
  memcpy(held->text + held->length, chunk, count);
  held->length += count;
  held->text[held->length] = '\0';
  if (!rejects_command_line(held->text))
    release_errors(held);
}

static void relay_errors(int source, struct held_errors *held) {
  char chunk[HELD_ERROR_LIMIT];
  ssize_t count;
  while ((count = read_chunk(source, chunk)) > 0)
    hold_or_print(held, chunk, (size_t)count);
}

#endif
