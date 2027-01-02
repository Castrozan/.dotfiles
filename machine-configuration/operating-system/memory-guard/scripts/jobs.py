import re
from dataclasses import dataclass

SYSTEM_PROGRAM_PATH = re.compile(
    r"^(/System/|/usr/libexec/|/usr/sbin/|/sbin/|/Library/(?!Developer/|Frameworks/|Java/))"
)
APPLICATION_PATH = re.compile(
    r"^.*?/(?P<name>[^/]+)\.app/Contents/(?!Developer/)", re.DOTALL
)
COMMANDS_PACKAGED_AS_APPLICATIONS = {"Python", "Python3", "Google Chrome for Testing"}
AGENT_PROGRAMS = {"claude", "codex", "opencode", "pi", "rex"}
LARGE_ENOUGH_TO_LOSE_PROTECTION = 0.5


@dataclass(frozen=True)
class Job:
    key: tuple
    processes: tuple

    @property
    def footprint(self):
        return sum(process.footprint for process in self.processes)

    @property
    def largest(self):
        return max(self.processes, key=lambda process: process.footprint)

    @property
    def stopped(self):
        return all(process.stopped for process in self.processes)


def application_name(path):
    match = APPLICATION_PATH.match(path)
    if match and match["name"] not in COMMANDS_PACKAGED_AS_APPLICATIONS:
        return match["name"]
    return None


def belongs_to_the_system(process):
    return not process.path or bool(SYSTEM_PROGRAM_PATH.match(process.path))


def is_recoverable_alone(process):
    program = process.path.rsplit("/", 1)[-1]
    return program.endswith("Renderer)") or program in AGENT_PROGRAMS - {"rex"}


def is_ordinary(process):
    program = process.path.rsplit("/", 1)[-1]
    return (
        not belongs_to_the_system(process)
        and application_name(process.path) is None
        and program not in AGENT_PROGRAMS
    )


def jobs_that_may_be_stopped(processes, physical_memory, own_pid):
    groups = {}
    jobs = []
    for process in processes:
        if process.pid == own_pid:
            continue
        if is_ordinary(process):
            groups.setdefault(process.group, []).append(process)
        elif (
            is_recoverable_alone(process)
            and process.footprint >= physical_memory * LARGE_ENOUGH_TO_LOSE_PROTECTION
        ):
            jobs.append(Job(("process", *process.identity), (process,)))
    jobs.extend(Job(("group", group), tuple(members)) for group, members in groups.items())
    return jobs
