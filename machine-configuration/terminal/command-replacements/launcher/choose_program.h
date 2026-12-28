#ifndef CHOOSE_PROGRAM_H
#define CHOOSE_PROGRAM_H

#include <fnmatch.h>
#include <stdlib.h>
#include <string.h>

#include "overlapping_paths.h"
#include "replacement.h"

static int is_switched_off(void) {
  const char *off = getenv("COMMAND_REPLACEMENTS_OFF");
  return off && strcmp(off, "1") == 0;
}

static int needs_original(const char *argument) {
  static const char *const patterns[] = {ARGUMENTS_FOR_ORIGINAL NULL};
  for (const char *const *pattern = patterns; *pattern; pattern++)
    if (fnmatch(*pattern, argument, 0) == 0)
      return 1;
  return 0;
}

static const char *const listed_options[] = {ONLY_WITH_OPTIONS NULL};

static int is_listed_option(const char *option) {
  for (const char *const *listed = listed_options; *listed; listed++)
    if (strcmp(*listed, option) == 0)
      return 1;
  return 0;
}

static int has_one_listed_option(char **arguments) {
  int option_count = 0;
  for (char **argument = arguments + 1; *argument; argument++) {
    if ((*argument)[0] != '-')
      continue;
    if (!is_listed_option(*argument))
      return 0;
    option_count++;
  }
  return option_count == 1;
}

static int belongs_to_original(int argument_count, char **arguments) {
  if (is_switched_off())
    return 1;
  if (listed_options[0] && !has_one_listed_option(arguments))
    return 1;
  for (char **argument = arguments + 1; *argument; argument++)
    if (needs_original(*argument))
      return 1;
  return OVERLAPPING_PATHS_FOR_ORIGINAL &&
         have_overlapping_paths(argument_count, arguments);
}

#endif
