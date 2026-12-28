#ifndef OVERLAPPING_PATHS_H
#define OVERLAPPING_PATHS_H

#include <stdlib.h>
#include <string.h>

static int path_character_rank(char character) {
  return character == '/' ? 1 : (unsigned char)character;
}

static int compare_paths(const void *left, const void *right) {
  const char *first = *(char *const *)left;
  const char *second = *(char *const *)right;
  while (*first && *first == *second) {
    first++;
    second++;
  }
  return path_character_rank(*first) - path_character_rank(*second);
}

static int is_same_or_inside(const char *path, const char *folder) {
  size_t length = strlen(folder);
  if (strncmp(path, folder, length) != 0)
    return 0;
  return path[length] == '\0' || path[length] == '/' ||
         folder[length - 1] == '/';
}

static int have_overlapping_paths(int argument_count, char **arguments) {
  char **paths = calloc((size_t)argument_count, sizeof *paths);
  if (!paths)
    return 1;
  size_t path_count = 0;
  for (char **argument = arguments + 1; *argument; argument++) {
    char *path = (*argument)[0] == '-' ? NULL : realpath(*argument, NULL);
    if (path)
      paths[path_count++] = path;
  }
  qsort(paths, path_count, sizeof *paths, compare_paths);
  int overlapping = 0;
  for (size_t index = 1; index < path_count; index++)
    if (is_same_or_inside(paths[index], paths[index - 1]))
      overlapping = 1;
  for (size_t index = 0; index < path_count; index++)
    free(paths[index]);
  free(paths);
  return overlapping;
}

#endif
