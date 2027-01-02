import os
import sys
import time

from commands import commands_that_may_be_killed, sessions_among
from darwin_processes import (
    end_processes,
    read_command_line,
    read_error_output,
    read_integer_setting,
    read_pages_written_to_swap,
    read_processes,
    still_runs,
)
from notices import (
    drop_old_notices,
    gigabytes,
    keep_notice,
    kill_notice,
    leave_notice,
    notify_person,
    record,
    shortened,
)
from shortage import Reading, ShortageJudge

SECONDS_BETWEEN_READINGS = 2
SECONDS_TO_FREE_MEMORY = 20
SECONDS_BETWEEN_WARNINGS = 1800
LISTED_IN_WARNING = 3
DISCARDED_OUTPUT = "/dev/null"


def error_outputs(processes):
    outputs = {}
    for process in processes:
        output = read_error_output(process)
        if output and output.path != DISCARDED_OUTPUT:
            outputs.setdefault(output, process.owner)
    return outputs


def leave_notices(command, sessions, notice):
    outputs_of_sessions = error_outputs(sessions)
    noticed = [
        output.path
        for output, owner in error_outputs(command.processes).items()
        if output not in outputs_of_sessions and leave_notice(output, owner, notice)
    ]
    if not noticed:
        keep_notice(command.largest.unix_session, notice)
    return noticed


class MemoryGuard:
    def __init__(self, username):
        self.username = username
        self.physical_memory = read_integer_setting("hw.memsize")
        self.page_size = read_integer_setting("hw.pagesize")
        self.judge = ShortageJudge(self.physical_memory)
        self.killed = ()
        self.last_kill = float("-inf")
        self.last_warning = float("-inf")

    def read_memory(self):
        return Reading(
            seconds=time.monotonic(),
            swap_written=read_pages_written_to_swap() * self.page_size,
            pressure=read_integer_setting("kern.memorystatus_vm_pressure_level"),
        )

    def is_freeing_memory(self):
        return time.monotonic() - self.last_kill < SECONDS_TO_FREE_MEMORY and any(
            still_runs(process) for process in self.killed
        )

    def check(self):
        drop_old_notices()
        if self.is_freeing_memory():
            return
        processes = read_processes()
        commands = commands_that_may_be_killed(processes, os.getpid())
        self.judge.observe(self.read_memory(), commands)
        command = self.judge.command_to_kill(commands)
        if command:
            self.kill(command, processes)
        elif self.judge.needs_warning():
            self.warn(processes)

    def kill(self, command, processes):
        command_line = shortened(read_command_line(command.largest))
        notice = kill_notice(command_line, command.footprint, self.physical_memory)
        noticed = []
        try:
            noticed = leave_notices(command, sessions_among(processes), notice)
        finally:
            end_processes(command.processes, None if noticed else command.shell)
        record(
            "killed",
            command=command_line,
            pids=[process.pid for process in command.processes],
            footprint=gigabytes(command.footprint),
            growth=gigabytes(self.judge.growth(command)),
            swapped_out=gigabytes(self.judge.swap_since(self.judge.filling_began)),
            seconds_short=round(self.judge.seconds_short),
            pressure=self.judge.readings[-1].pressure,
            notice_left_in=noticed,
        )
        self.killed = command.processes
        self.last_kill = time.monotonic()
        self.judge.start_over()

    def warn(self, processes):
        if self.judge.readings[-1].seconds - self.last_warning < (
            SECONDS_BETWEEN_WARNINGS
        ):
            return
        self.last_warning = self.judge.readings[-1].seconds
        largest = sorted(processes, key=lambda process: -process.footprint)
        names = ", ".join(
            f"{process.program} {gigabytes(process.footprint)}"
            for process in largest[:LISTED_IN_WARNING]
        )
        record("nothing_to_kill", largest=names)
        notify_person(
            self.username,
            "Memory is running out and no command is using it up, so nothing was "
            f"killed. Largest: {names}",
        )


def main():
    guard = MemoryGuard(sys.argv[1])
    record("started", memory=gigabytes(guard.physical_memory))
    while True:
        guard.check()
        time.sleep(SECONDS_BETWEEN_READINGS)


if __name__ == "__main__":
    main()
