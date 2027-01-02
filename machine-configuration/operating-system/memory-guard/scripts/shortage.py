from collections import deque
from dataclasses import dataclass

GIGABYTE = 1024**3
WINDOW_SECONDS = 10
SWAP_PER_SECOND_WHEN_SHORT = GIGABYTE / 10
SWAP_IN_SHORTAGE_BEFORE_KILLING = 3 * GIGABYTE
CRITICAL_PRESSURE = 4
SMALLEST_KILLABLE_SHARE = 0.2
GROWTH_IN_WINDOW = GIGABYTE // 4
SECONDS_BEFORE_KILLING_A_STEADY_COMMAND = 30
SECONDS_BEFORE_WARNING = 60


@dataclass(frozen=True)
class Reading:
    seconds: float
    swap_written: int
    pressure: int


class ShortageJudge:
    def __init__(self, physical_memory):
        self.physical_memory = physical_memory
        self.start_over()

    def start_over(self):
        self.readings = deque()
        self.footprints = deque()
        self.shortage_began = None

    def observe(self, reading, commands):
        self.readings.append(reading)
        self.footprints.append({command.key: command.footprint for command in commands})
        while (
            len(self.readings) > 2
            and reading.seconds - self.readings[1].seconds >= WINDOW_SECONDS
        ):
            self.readings.popleft()
            self.footprints.popleft()
        if not self.is_short():
            self.shortage_began = None
        elif self.shortage_began is None:
            self.shortage_began = self.readings[0]

    def is_critical(self):
        return self.readings[-1].pressure >= CRITICAL_PRESSURE

    def is_short(self):
        first, last = self.readings[0], self.readings[-1]
        seconds = max(last.seconds - first.seconds, WINDOW_SECONDS)
        written = last.swap_written - first.swap_written
        return self.is_critical() or written >= SWAP_PER_SECOND_WHEN_SHORT * seconds

    def is_serious(self):
        return (
            self.is_critical()
            or self.swap_in_shortage >= SWAP_IN_SHORTAGE_BEFORE_KILLING
        )

    @property
    def swap_in_shortage(self):
        return self.readings[-1].swap_written - self.shortage_began.swap_written

    @property
    def seconds_short(self):
        if self.shortage_began is None:
            return 0
        return self.readings[-1].seconds - self.shortage_began.seconds

    def growth(self, command):
        return command.footprint - self.footprints[0].get(command.key, 0)

    def command_to_kill(self, commands):
        if self.shortage_began is None:
            return None
        smallest = self.physical_memory * SMALLEST_KILLABLE_SHARE
        large = [command for command in commands if command.footprint >= smallest]
        growing = [
            command for command in large if self.growth(command) >= GROWTH_IN_WINDOW
        ]
        if growing and self.is_serious():
            return max(growing, key=self.growth)
        if large and self.seconds_short >= SECONDS_BEFORE_KILLING_A_STEADY_COMMAND:
            return max(large, key=lambda command: command.footprint)
        return None

    def needs_warning(self):
        return self.seconds_short >= SECONDS_BEFORE_WARNING
