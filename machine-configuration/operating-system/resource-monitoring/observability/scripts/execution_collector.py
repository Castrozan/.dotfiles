import os
import pwd
import signal
import stat
import subprocess
import sys
import threading
import time

from darwin_exec import darwin_launches
from launch_history import LaunchHistory, history_directory
from linux_exec import linux_launches

AUDIT_HEALTH_INTERVAL_SECONDS = 30


def status(source, state, **details):
    return {
        "record": "status",
        "time_ns": time.time_ns(),
        "source": source,
        "state": state,
        **details,
    }


def gap(reason, **details):
    return {"record": "gap", "time_ns": time.time_ns(), "reason": reason, **details}


def audit_status(auditctl):
    result = subprocess.run(
        [auditctl, "-s"], capture_output=True, text=True, timeout=5, check=True
    )
    fields = dict(
        line.split(maxsplit=1) for line in result.stdout.splitlines() if " " in line
    )
    return {name: int(fields[name]) for name in ("enabled", "pid", "lost")}


def watch_audit(auditctl, store, stopped):
    previous_lost = None
    while not stopped.is_set():
        previous_lost = record_audit_status(auditctl, store, previous_lost)
        stopped.wait(AUDIT_HEALTH_INTERVAL_SECONDS)


def record_audit_status(auditctl, store, previous_lost):
    try:
        native_status = audit_status(auditctl)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        store(gap("linux-audit-status-unavailable"))
        return previous_lost
    lost = native_status["lost"]
    record_audit_loss(store, previous_lost, lost)
    state = (
        "running"
        if native_status["enabled"] and native_status["pid"]
        else "unavailable"
    )
    store(status("linux-audit", state, kernel_lost=lost))
    return lost


def record_audit_loss(store, previous_lost, lost):
    if previous_lost is None:
        return
    if lost > previous_lost:
        store(gap("linux-audit-kernel-loss", lost=lost - previous_lost))
    elif lost < previous_lost:
        store(gap("linux-audit-loss-counter-reset"))


def record_linux(auditctl, store):
    stopped = threading.Event()
    monitor = threading.Thread(target=watch_audit, args=(auditctl, store, stopped))
    monitor.start()
    try:
        for event in linux_launches(sys.stdin.buffer):
            store(event)
    finally:
        stopped.set()
        monitor.join()


def record_darwin(source_pipe, store):
    if not stat.S_ISFIFO(os.lstat(source_pipe).st_mode):
        raise RuntimeError("Endpoint Security source must be a private FIFO")
    with open(source_pipe, "rb") as source:
        store_darwin_events(darwin_launches(source), store)
    raise RuntimeError("Endpoint Security stream ended")


def store_darwin_events(events, store):
    last_heartbeat = 0
    for event in events:
        timestamp = time.monotonic()
        if (
            event["record"] == "exec"
            and timestamp - last_heartbeat >= AUDIT_HEALTH_INTERVAL_SECONDS
        ):
            store(status("darwin-endpoint-security", "running"))
            last_heartbeat = timestamp
        store(event)


def stop(_signum, _frame):
    raise SystemExit(0)


def record(platform, username, native_source):
    reader_uid = pwd.getpwnam(username).pw_uid
    source = "linux-audit" if platform == "linux" else "darwin-endpoint-security"
    with LaunchHistory(history_directory(), reader_uid) as history:
        lock = threading.Lock()

        def store(event):
            with lock:
                history.append(event)

        store(status(source, "starting", collector_pid=os.getpid()))
        state = "stopped"
        try:
            if platform == "linux":
                record_linux(native_source, store)
            else:
                record_darwin(native_source, store)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            state = "failed"
            print(f"dotfiles execution source failed: {error}", file=sys.stderr)
            return 1
        finally:
            store(status(source, state))
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    sys.exit(record(*sys.argv[1:]))
