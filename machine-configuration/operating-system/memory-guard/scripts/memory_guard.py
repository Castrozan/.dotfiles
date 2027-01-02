import json
import os
import signal
import sys
import time
from pathlib import Path

from darwin_processes import (
    read_integer_setting,
    read_pages_written_to_swap,
    read_processes,
    signal_processes,
)
from jobs import jobs_that_may_be_stopped
from notices import Messenger, gigabytes, owning_pane, record, shown_command
from shortage import WINDOW_SECONDS, Reading, ShortageJudge

SECONDS_BETWEEN_READINGS = 2
SECONDS_TO_END_CLEANLY = 5
SECONDS_BETWEEN_WARNINGS = 1800
LISTED_IN_WARNING = 3
PAUSED_PROCESSES_FILE = Path("/var/db/memory-guard-paused.json")


def load_paused():
    if not PAUSED_PROCESSES_FILE.exists():
        return set()
    return {
        (pid, tuple(started))
        for pid, started in json.loads(PAUSED_PROCESSES_FILE.read_text())
    }


def save_paused(paused):
    written = PAUSED_PROCESSES_FILE.with_suffix(".new")
    written.write_text(json.dumps(sorted(paused)))
    written.replace(PAUSED_PROCESSES_FILE)


class MemoryGuard:
    def __init__(self, username):
        self.physical_memory = read_integer_setting("hw.memsize")
        self.page_size = read_integer_setting("hw.pagesize")
        self.judge = ShortageJudge(self.physical_memory)
        self.messenger = Messenger(username)
        self.paused = load_paused()
        self.ending = []
        self.told = set()
        self.last_warning = float("-inf")

    def read_memory(self):
        available_percent = read_integer_setting("kern.memorystatus_level")
        return Reading(
            seconds=time.monotonic(),
            swap_written=read_pages_written_to_swap() * self.page_size,
            pressure=read_integer_setting("kern.memorystatus_vm_pressure_level"),
            available=self.physical_memory * available_percent // 100,
        )

    def check(self):
        processes = read_processes()
        jobs = jobs_that_may_be_stopped(processes, self.physical_memory, os.getpid())
        self.judge.observe(self.read_memory(), jobs)
        self.finish_ending()
        self.forget_processes_no_longer_paused(processes)
        job = self.judge.job_to_stop(jobs)
        if job:
            self.stop(job, processes)
        elif self.paused:
            self.resume_one_that_fits(jobs)
        if not job and self.judge.needs_warning():
            self.warn(processes)

    def stop(self, job, processes):
        signal_processes(job.processes, signal.SIGSTOP)
        self.judge.last_stop = self.judge.now
        parents = {process.pid: process.parent for process in processes}
        command = shown_command(job.largest.pid) or job.largest.path
        pane = owning_pane(job.largest, parents)
        ends = self.judge.can_never_fit(job)
        if ends:
            signal_processes(job.processes, signal.SIGTERM)
            signal_processes(job.processes, signal.SIGCONT)
            self.ending.append((time.monotonic() + SECONDS_TO_END_CLEANLY, job))
        else:
            self.change_paused(
                self.paused | {process.identity for process in job.processes}
            )
        self.announce_stop(job, command, pane, ends)

    def announce_stop(self, job, command, pane, ends):
        record(
            "ended" if ends else "paused",
            command=command,
            pids=[process.pid for process in job.processes],
            footprint=gigabytes(job.footprint),
            swap_written=gigabytes(self.judge.swap_written_in_window),
            pane=pane,
        )
        announcement = (job.key, job.largest.identity, ends)
        if announcement in self.told:
            return
        self.told.add(announcement)
        held = gigabytes(job.footprint)
        reason = (
            f"`{command}` held {held} while this Mac, with "
            f"{gigabytes(self.physical_memory)} in all, was running out of memory "
            f"({gigabytes(self.judge.swap_written_in_window)} written to swap in "
            f"{WINDOW_SECONDS} seconds)."
        )
        advice = (
            "Make it hold less at once, such as by reading its input in pieces, "
            "or run it on chise."
        )
        if ends:
            self.messenger.deliver(
                pane,
                f"The memory guard ended your job. {reason} It can never fit here, so "
                f"running it again unchanged ends the same way. {advice}",
                f"Ended {command}: it held {held}, more than this Mac has.",
            )
            return
        pids = " ".join(str(process.pid) for process in job.processes)
        self.messenger.deliver(
            pane,
            f"The memory guard paused your job, and nothing in it is lost. {reason} "
            f"It goes on by itself once {held} are free. If it will grow further, end "
            f"it with `kill -KILL {pids}`. {advice}",
            f"Paused {command}: it held {held} and memory was running out.",
        )

    def finish_ending(self):
        waiting = []
        for deadline, job in self.ending:
            if time.monotonic() >= deadline:
                signal_processes(job.processes, signal.SIGKILL)
            else:
                waiting.append((deadline, job))
        self.ending = waiting

    def change_paused(self, paused):
        if paused != self.paused:
            save_paused(paused)
            self.paused = paused

    def forget_processes_no_longer_paused(self, processes):
        self.change_paused(
            self.paused & {process.identity for process in processes if process.stopped}
        )

    def resume_one_that_fits(self, jobs):
        waiting = [
            job
            for job in jobs
            if any(process.identity in self.paused for process in job.processes)
        ]
        if not waiting:
            return
        job = min(waiting, key=lambda job: job.footprint)
        if not self.judge.has_room_for(job):
            return
        signal_processes(job.processes, signal.SIGCONT)
        self.change_paused(
            self.paused - {process.identity for process in job.processes}
        )
        self.judge.last_stop = self.judge.now
        record(
            "resumed",
            pids=[process.pid for process in job.processes],
            footprint=gigabytes(job.footprint),
        )

    def warn(self, processes):
        if self.judge.now - self.last_warning < SECONDS_BETWEEN_WARNINGS:
            return
        self.last_warning = self.judge.now
        largest = sorted(processes, key=lambda process: -process.footprint)
        names = ", ".join(
            f"{process.path.rsplit('/', 1)[-1]} {gigabytes(process.footprint)}"
            for process in largest[:LISTED_IN_WARNING]
        )
        record("nothing_to_stop", largest=names)
        self.messenger.deliver(
            None, "", f"Memory is running out and no single job causes it. Largest: {names}"
        )


def main():
    guard = MemoryGuard(sys.argv[1])
    record("started", memory=gigabytes(guard.physical_memory))
    while True:
        guard.check()
        time.sleep(SECONDS_BETWEEN_READINGS)


if __name__ == "__main__":
    main()
