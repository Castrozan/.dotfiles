from collections import deque
from dataclasses import dataclass

GIGABYTE = 1024**3
WINDOW_SECONDS = 10
SWAP_WRITTEN_IN_WINDOW = 1 * GIGABYTE
CRITICAL_PRESSURE = 4
SMALLEST_STOPPABLE_SHARE = 0.2
GROWTH_IN_WINDOW = GIGABYTE // 4
SECONDS_BEFORE_STOPPING_A_STEADY_JOB = 30
SECONDS_BEFORE_WARNING = 60
SECONDS_BETWEEN_STOPS = 4
CALM_SECONDS_BEFORE_RESUMING = 30
SPARE_SHARE_WHEN_RESUMING = 0.1


@dataclass(frozen=True)
class Reading:
    seconds: float
    swap_written: int
    pressure: int
    available: int


class ShortageJudge:
    def __init__(self, physical_memory):
        self.physical_memory = physical_memory
        self.readings = deque()
        self.footprints = deque()
        self.short_since = None
        self.last_short = float("-inf")
        self.last_stop = float("-inf")

    def observe(self, reading, jobs):
        self.readings.append(reading)
        self.footprints.append({job.key: job.footprint for job in jobs})
        while reading.seconds - self.readings[0].seconds > WINDOW_SECONDS:
            self.readings.popleft()
            self.footprints.popleft()
        if self.is_short():
            self.last_short = reading.seconds
            if self.short_since is None:
                self.short_since = reading.seconds
        else:
            self.short_since = None

    @property
    def now(self):
        return self.readings[-1].seconds

    @property
    def swap_written_in_window(self):
        return self.readings[-1].swap_written - self.readings[0].swap_written

    @property
    def seconds_short(self):
        return 0 if self.short_since is None else self.now - self.short_since

    def is_short(self):
        return (
            self.swap_written_in_window >= SWAP_WRITTEN_IN_WINDOW
            or self.readings[-1].pressure >= CRITICAL_PRESSURE
        )

    def growth(self, job):
        return job.footprint - self.footprints[0].get(job.key, 0)

    def job_to_stop(self, jobs):
        if self.short_since is None or self.now - self.last_stop < SECONDS_BETWEEN_STOPS:
            return None
        smallest = self.physical_memory * SMALLEST_STOPPABLE_SHARE
        large = [job for job in jobs if job.footprint >= smallest and not job.stopped]
        growing = [job for job in large if self.growth(job) >= GROWTH_IN_WINDOW]
        if growing:
            return max(growing, key=self.growth)
        if large and self.seconds_short >= SECONDS_BEFORE_STOPPING_A_STEADY_JOB:
            return max(large, key=lambda job: job.footprint)
        return None

    def can_never_fit(self, job):
        return job.footprint >= self.physical_memory

    def has_room_for(self, job):
        spare = self.physical_memory * SPARE_SHARE_WHEN_RESUMING
        return (
            self.now - max(self.last_short, self.last_stop) >= CALM_SECONDS_BEFORE_RESUMING
            and self.readings[-1].available >= job.footprint + spare
        )

    def needs_warning(self):
        return self.seconds_short >= SECONDS_BEFORE_WARNING
