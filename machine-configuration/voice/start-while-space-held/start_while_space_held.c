#include <ApplicationServices/ApplicationServices.h>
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

static const double LONGER_THAN_A_TYPED_SPACE_SECONDS = 0.150;

static bool is_down(CGKeyCode key) {
  return CGEventSourceKeyState(kCGEventSourceStateCombinedSessionState, key);
}

static bool only_space_is_down(void) {
  for (CGKeyCode key = 0; key < KEY_COUNT; key++) {
    bool is_modifier = key >= FIRST_MODIFIER_KEY && key <= LAST_MODIFIER_KEY;
    if (key != SPACE_KEY && !is_modifier && is_down(key))
      return false;
  }
  return is_down(SPACE_KEY);
}

static bool space_stays_down(void) {
  double held = CGEventSourceSecondsSinceLastEventType(
      kCGEventSourceStateCombinedSessionState, kCGEventKeyDown);
  CFAbsoluteTime pressed = CFAbsoluteTimeGetCurrent() - held;
  while (only_space_is_down()) {
    if (CFAbsoluteTimeGetCurrent() - pressed >=
        LONGER_THAN_A_TYPED_SPACE_SECONDS)
      return true;
    usleep(POLL_MICROSECONDS);
  }
  return false;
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

static const char *start_recording(void) {
  int connection = connect_to_blood_hex();
  if (connection < 0)
    return system("hex-dictation start >&2") == 0
               ? "started"
               : "hex-dictation could not start";

  const char start[] = "start\n";
  static char reply[512];
  memset(reply, 0, sizeof reply);
  bool is_answered =
      write(connection, start, strlen(start)) == (ssize_t)strlen(start) &&
      read(connection, reply, sizeof reply - 1) > 0;
  close(connection);
  if (!is_answered)
    return "Blood Hex did not answer `start`";
  reply[strcspn(reply, "\n")] = 0;
  return strncmp(reply, "err", 3) == 0 ? reply : "started";
}

int main(void) {
  signal(SIGPIPE, SIG_IGN);
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
  only_space_is_down();
  char press[64];
  while (fgets(press, sizeof press, stdin)) {
    puts(space_stays_down() ? start_recording() : "released");
    if (fflush(stdout) != 0)
      return 1;
  }
  return 0;
}
