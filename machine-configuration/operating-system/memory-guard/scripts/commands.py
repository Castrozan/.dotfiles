import re
from dataclasses import dataclass

from darwin_processes import has_app_role, read_command_line

SYSTEM_PROGRAM_PATH = re.compile(
    r"^(/System/|/usr/libexec/|/usr/sbin/|/sbin/|/Library/(?!Developer/|Frameworks/|Java/))"
)
APPLICATION_PATH = re.compile(
    r"^.*?/(?P<name>[^/]+)\.app/Contents/(?!Developer/)", re.DOTALL
)
COMMANDS_PACKAGED_AS_APPLICATIONS = {"Python", "Python3", "Google Chrome for Testing"}
SESSION_PROGRAMS = {
    "claude",
    "codex",
    "codex-code-mode-host",
    "codex-exec-server",
    "grok",
    "opencode",
    "pi",
}
SEARCH_TOOLS_INSIDE_CLAUDE = {"bfs", "rg", "ugrep"}
REMOTE_LOGIN_PROGRAMS = {"sshd", "sshd-session"}
SHELL = "bash"
UNIX_SESSION_OF_LAUNCHD = 1


@dataclass(frozen=True)
class Command:
    key: tuple
    processes: tuple

    @property
    def footprint(self):
        return sum(process.footprint for process in self.processes)

    @property
    def largest(self):
        return max(self.processes, key=lambda process: process.footprint)

    @property
    def shell(self):
        for process in self.processes:
            if process.pid == process.unix_session and process.program == SHELL:
                return process
        return None


def is_application(process):
    match = APPLICATION_PATH.match(process.path)
    return bool(match) and match["name"] not in COMMANDS_PACKAGED_AS_APPLICATIONS


def is_application_with_windows(process):
    return is_application(process) and has_app_role(process)


def is_ordinary(process):
    return not SYSTEM_PROGRAM_PATH.match(process.path) and not is_application(process)


def is_session(process):
    if process.program not in SESSION_PROGRAMS:
        return False
    started_as = read_command_line(process).partition(" ")[0]
    return started_as not in SEARCH_TOOLS_INSIDE_CLAUDE


def sessions_among(processes):
    return [process for process in processes if is_session(process)]


def login_shells_among(processes):
    logins = {
        process.pid for process in processes if process.program in REMOTE_LOGIN_PROGRAMS
    }
    return [
        process
        for process in processes
        if process.parent in logins and process.program == SHELL
    ]


def with_everything_they_run_in(starting, processes):
    by_pid = {process.pid: process for process in processes}
    found = set()
    for process in starting:
        while process and process.pid not in found:
            found.add(process.pid)
            process = by_pid.get(process.parent)
    return found


def everything_they_run(starting, processes):
    children = {}
    for process in processes:
        children.setdefault(process.parent, []).append(process)
    found = set()
    waiting = [process.pid for process in starting]
    while waiting:
        for child in children.get(waiting.pop(), []):
            if child.pid not in found and not is_application_with_windows(child):
                found.add(child.pid)
                waiting.append(child.pid)
    return found


def key_of_its_command(process, session_groups):
    if process.group in session_groups:
        return ("process", *process.identity)
    if process.unix_session > UNIX_SESSION_OF_LAUNCHD and not process.has_terminal:
        return ("unix_session", process.unix_session)
    return ("group", process.group)


def commands_that_may_be_killed(processes, own_pid):
    sessions = sessions_among(processes)
    callers = sessions + login_shells_among(processes)
    protected = with_everything_they_run_in(callers, processes) | {own_pid}
    called = everything_they_run(callers, processes)
    session_groups = {session.group for session in sessions}
    members = {}
    for process in processes:
        if process.pid in protected or not process.path:
            continue
        if process.pid not in called and not is_ordinary(process):
            continue
        key = key_of_its_command(process, session_groups)
        members.setdefault(key, []).append(process)
    return [Command(key, tuple(grouped)) for key, grouped in members.items()]
