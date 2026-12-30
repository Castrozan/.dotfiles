#include <ApplicationServices/ApplicationServices.h>
#include <pthread.h>
#include <pthread/qos.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <unistd.h>

enum {
  SPACE_KEY = 49,
  FIRST_MODIFIER_KEY = 54,
  LAST_MODIFIER_KEY = 63,
  KEY_COUNT = 128,
  POLL_MICROSECONDS = 4000
};

static const double RECORDING_STARTS_AFTER_SECONDS = 0.150;
static const double LONGEST_TYPED_SPACE_SECONDS = 0.300;

static CFMachPortRef space_repeat_filter;

static bool is_down(CGKeyCode key) {
  return CGEventSourceKeyState(kCGEventSourceStateCombinedSessionState, key);
}

static bool is_down_on_the_keyboard(CGKeyCode key) {
  return is_down(key) &&
         CGEventSourceKeyState(kCGEventSourceStateHIDSystemState, key);
}

static bool only_space_is_down(void) {
  for (CGKeyCode key = 0; key < KEY_COUNT; key++) {
    bool is_modifier = key >= FIRST_MODIFIER_KEY && key <= LAST_MODIFIER_KEY;
    if (key != SPACE_KEY && !is_modifier && is_down_on_the_keyboard(key))
      return false;
  }
  return is_down(SPACE_KEY);
}

static double seconds_since(CGEventType type) {
  return CGEventSourceSecondsSinceLastEventType(
      kCGEventSourceStateCombinedSessionState, type);
}

static bool only_space_stays_down_until(CFAbsoluteTime end) {
  while (only_space_is_down()) {
    if (CFAbsoluteTimeGetCurrent() >= end)
      return true;
    usleep(POLL_MICROSECONDS);
  }
  return false;
}

static CGEventRef drop_space_repeat(CGEventTapProxy proxy, CGEventType type,
                                    CGEventRef event, void *context) {
  (void)proxy;
  (void)context;
  if (type != kCGEventKeyDown)
    return event;
  bool is_space = CGEventGetIntegerValueField(
                      event, kCGKeyboardEventKeycode) == SPACE_KEY;
  bool is_repeat =
      CGEventGetIntegerValueField(event, kCGKeyboardEventAutorepeat) != 0;
  return is_space && is_repeat ? NULL : event;
}

static void *run_space_repeat_filter(void *context) {
  (void)context;
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
  CFRunLoopSourceRef source =
      CFMachPortCreateRunLoopSource(NULL, space_repeat_filter, 0);
  CFRunLoopAddSource(CFRunLoopGetCurrent(), source, kCFRunLoopCommonModes);
  CFRunLoopRun();
  return NULL;
}

static void prepare_space_repeat_filter(void) {
  space_repeat_filter = CGEventTapCreate(
      kCGSessionEventTap, kCGHeadInsertEventTap, kCGEventTapOptionDefault,
      CGEventMaskBit(kCGEventKeyDown), drop_space_repeat, NULL);
  if (!space_repeat_filter)
    return;
  CGEventTapEnable(space_repeat_filter, false);
  pthread_t thread;
  pthread_create(&thread, NULL, run_space_repeat_filter, NULL);
}

static void filter_space_repeats(bool is_filtering) {
  if (space_repeat_filter)
    CGEventTapEnable(space_repeat_filter, is_filtering);
}

static int connect_to_blood_hex(void) {
  const char *home = getenv("HOME");
  struct sockaddr_un address = {.sun_family = AF_UNIX};
  if (!home || snprintf(address.sun_path, sizeof address.sun_path,
                        "%s/.blood-hex/ctl.sock",
                        home) >= (int)sizeof address.sun_path)
    return -1;
  int connection = socket(AF_UNIX, SOCK_STREAM, 0);
  if (connection < 0)
    return -1;
  struct timeval patience = {.tv_sec = 5};
  setsockopt(connection, SOL_SOCKET, SO_RCVTIMEO, &patience, sizeof patience);
  if (connect(connection, (struct sockaddr *)&address, sizeof address) == 0)
    return connection;
  close(connection);
  return -1;
}

static const char *failure_to_tell_hex(const char *command) {
  int connection = connect_to_blood_hex();
  if (connection < 0) {
    char fallback[64];
    snprintf(fallback, sizeof fallback, "hex-dictation %s >&2", command);
    return system(fallback) == 0 ? NULL : "hex-dictation failed";
  }

  char request[32];
  int length = snprintf(request, sizeof request, "%s\n", command);
  static char reply[512];
  memset(reply, 0, sizeof reply);
  bool is_answered = write(connection, request, length) == length &&
                     read(connection, reply, sizeof reply - 1) > 0;
  close(connection);
  if (!is_answered)
    return "Blood Hex did not answer";
  reply[strcspn(reply, "\n")] = 0;
  return strncmp(reply, "err", 3) == 0 ? reply : NULL;
}

static bool is_longer_than_typed(CFAbsoluteTime pressed) {
  if (only_space_stays_down_until(pressed + LONGEST_TYPED_SPACE_SECONDS))
    return true;
  if (is_down(SPACE_KEY))
    return false;
  CFAbsoluteTime released =
      CFAbsoluteTimeGetCurrent() - seconds_since(kCGEventKeyUp);
  return released - pressed >= LONGEST_TYPED_SPACE_SECONDS;
}

static void say(const char *line) {
  if (puts(line) < 0 || fflush(stdout) != 0)
    exit(1);
}

static void follow_press(void) {
  CFAbsoluteTime pressed =
      CFAbsoluteTimeGetCurrent() - seconds_since(kCGEventKeyDown);
  if (!only_space_stays_down_until(pressed + RECORDING_STARTS_AFTER_SECONDS)) {
    say("typed");
    return;
  }

  filter_space_repeats(true);
  const char *failure = failure_to_tell_hex("start");
  if (failure) {
    say(failure);
  } else if (!is_longer_than_typed(pressed)) {
    failure = failure_to_tell_hex("cancel");
    say(failure ? failure : "typed");
  } else {
    say("held");
    while (is_down(SPACE_KEY))
      usleep(POLL_MICROSECONDS);
    say("released");
  }
  filter_space_repeats(false);
}

int main(void) {
  signal(SIGPIPE, SIG_IGN);
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
  prepare_space_repeat_filter();
  only_space_is_down();
  char press[64];
  while (fgets(press, sizeof press, stdin))
    follow_press();
  return 0;
}
