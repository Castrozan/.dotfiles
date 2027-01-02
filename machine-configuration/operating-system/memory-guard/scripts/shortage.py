from collections import deque
from dataclasses import dataclass

GIGABYTE = 1024**3
WINDOW_SECONDS = 10
SWAP_PER_SECOND_WHEN_SHORT = GIGABYTE / 10
SWAP_PER_SECOND_WHEN_FILLING = GIGABYTE / 100
SWAP_BEFORE_KILLING = 3 * GIGABYTE
CRITICAL_PRESSURE = 4
SMALLEST_KILLABLE_SHARE = 0.2
OVERSIZED_SHARE = 0.5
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
        self.filling_began = None

    def observe(self, reading, commands):
        self.readings.append(reading)
        self.footprints.append({command.key: command.footprint for command in commands})
        while (
            len(self.readings) > 2
            and reading.seconds - self.readings[1].seconds >= WINDOW_SECONDS
        ):
            self.readings.popleft()
            self.footprints.popleft()
        self.shortage_began = self.beginning(
            self.shortage_began, SWAP_PER_SECOND_WHEN_SHORT
        )
        self.filling_began = self.beginning(
            self.filling_began, SWAP_PER_SECOND_WHEN_FILLING
        )

    def is_critical(self):
        return self.readings[-1].pressure >= CRITICAL_PRESSURE

    def beginning(self, known_beginning, swap_per_second):
        first, last = self.readings[0], self.readings[-1]
        seconds = max(last.seconds - first.seconds, WINDOW_SECONDS)
        written = last.swap_written - first.swap_written
        if self.is_critical() or written >= swap_per_second * seconds:
            return known_beginning or first
        return None

    def swap_since(self, beginning):
        if beginning is None:
            return 0
        return self.readings[-1].swap_written - beginning.swap_written

    @property
    def seconds_short(self):
        if self.shortage_began is None:
            return 0
        return self.readings[-1].seconds - self.shortage_began.seconds

    def growth(self, command):
        return command.footprint - self.footprints[0].get(command.key, 0)

    def command_to_kill(self, commands):
        def holding(share):
            smallest = self.physical_memory * share
            return [command for command in commands if command.footprint >= smallest]

        def growing(candidates):
            return [
                command
                for command in candidates
                if self.growth(command) >= GROWTH_IN_WINDOW
            ]

        large = holding(SMALLEST_KILLABLE_SHARE)
        runaways = []
        if (
            self.is_critical()
            or self.swap_since(self.shortage_began) >= SWAP_BEFORE_KILLING
        ):
            runaways = growing(large)
        elif self.swap_since(self.filling_began) >= SWAP_BEFORE_KILLING:
            runaways = growing(holding(OVERSIZED_SHARE))
        if runaways:
            return max(runaways, key=self.growth)
        if large and self.seconds_short >= SECONDS_BEFORE_KILLING_A_STEADY_COMMAND:
            return max(large, key=lambda command: command.footprint)
        return None

    def needs_warning(self):
        return self.seconds_short >= SECONDS_BEFORE_WARNING
