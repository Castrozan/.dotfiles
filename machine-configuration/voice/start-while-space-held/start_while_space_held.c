#include <ApplicationServices/ApplicationServices.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <unistd.h>

enum { SPACE_KEY = 49, SPACE_WAS_RELEASED = 3 };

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

int main(void) {
  if (!CGEventSourceKeyState(kCGEventSourceStateCombinedSessionState,
                             SPACE_KEY))
    return SPACE_WAS_RELEASED;

  int connection = connect_to_blood_hex();
  if (connection < 0) {
    execlp("hex-dictation", "hex-dictation", "start", (char *)NULL);
    perror("hex-dictation");
    return 1;
  }

  const char start[] = "start\n";
  char reply[512] = "";
  if (write(connection, start, strlen(start)) != (ssize_t)strlen(start) ||
      read(connection, reply, sizeof reply - 1) <= 0) {
    perror("Blood Hex did not answer `start`");
    return 1;
  }
  if (strncmp(reply, "err", 3) == 0) {
    fprintf(stderr, "Blood Hex refused `start`: %s", reply);
    return 1;
  }
  return 0;
}
