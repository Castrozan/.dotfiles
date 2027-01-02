import ctypes
import os
from dataclasses import dataclass

LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
LIBC = ctypes.CDLL("/usr/lib/libSystem.dylib", use_errno=True)
RESOURCE_USAGE_FLAVOR = 4
BASIC_INFORMATION_FLAVOR = 3
STOPPED_STATUS = 4
MAXIMUM_PATH_BYTES = 4096
VIRTUAL_MEMORY_FLAVOR = 4


class ResourceUsage(ctypes.Structure):
    _fields_ = [
        ("uuid", ctypes.c_uint8 * 16),
        ("before_footprint", ctypes.c_uint64 * 7),
        ("physical_footprint", ctypes.c_uint64),
        ("after_footprint", ctypes.c_uint64 * 56),
    ]


class BasicInformation(ctypes.Structure):
    _fields_ = [
        ("flags", ctypes.c_uint32),
        ("status", ctypes.c_uint32),
        ("exit_status", ctypes.c_uint32),
        ("pid", ctypes.c_uint32),
        ("parent", ctypes.c_uint32),
        ("owner", ctypes.c_uint32),
        ("other_identifiers", ctypes.c_uint32 * 6),
        ("names", ctypes.c_char * 48),
        ("open_files", ctypes.c_uint32),
        ("group", ctypes.c_uint32),
        ("terminal", ctypes.c_uint32 * 3),
        ("nice", ctypes.c_int32),
        ("start_seconds", ctypes.c_uint64),
        ("start_microseconds", ctypes.c_uint64),
    ]


class VirtualMemoryStatistics(ctypes.Structure):
    _fields_ = [
        ("page_counts", ctypes.c_uint32 * 4),
        ("fault_counts", ctypes.c_uint64 * 9),
        ("purgeable_and_speculative", ctypes.c_uint32 * 2),
        ("decompressions", ctypes.c_uint64),
        ("compressions", ctypes.c_uint64),
        ("swapins", ctypes.c_uint64),
        ("swapouts", ctypes.c_uint64),
        ("later_counts", ctypes.c_uint32 * 4),
        ("uncompressed_pages", ctypes.c_uint64),
    ]


HOST_PORT = LIBC.mach_host_self()


@dataclass(frozen=True)
class Process:
    pid: int
    parent: int
    group: int
    owner: int
    started: tuple
    stopped: bool
    path: str
    footprint: int

    @property
    def identity(self):
        return self.pid, self.started


def read_integer_setting(name):
    value = ctypes.c_uint64(0)
    size = ctypes.c_size_t(ctypes.sizeof(value))
    if LIBC.sysctlbyname(
        name.encode(), ctypes.byref(value), ctypes.byref(size), None, 0
    ):
        raise OSError(ctypes.get_errno(), f"cannot read {name}")
    return value.value


def read_pages_written_to_swap():
    statistics = VirtualMemoryStatistics()
    count = ctypes.c_uint32(ctypes.sizeof(statistics) // 4)
    failure = LIBC.host_statistics64(
        HOST_PORT, VIRTUAL_MEMORY_FLAVOR, ctypes.byref(statistics), ctypes.byref(count)
    )
    if failure:
        raise OSError(failure, "cannot read virtual memory statistics")
    return statistics.swapouts


def read_basic_information(pid):
    information = BasicInformation()
    size = ctypes.sizeof(information)
    written = LIBPROC.proc_pidinfo(
        pid,
        BASIC_INFORMATION_FLAVOR,
        ctypes.c_uint64(0),
        ctypes.byref(information),
        size,
    )
    return information if written == size else None


def read_footprint(pid):
    usage = ResourceUsage()
    if LIBPROC.proc_pid_rusage(pid, RESOURCE_USAGE_FLAVOR, ctypes.byref(usage)):
        return None
    return usage.physical_footprint


def read_path(pid):
    buffer = ctypes.create_string_buffer(MAXIMUM_PATH_BYTES)
    LIBPROC.proc_pidpath(pid, buffer, MAXIMUM_PATH_BYTES)
    return os.fsdecode(buffer.value)


def list_process_identifiers():
    capacity = LIBPROC.proc_listallpids(None, 0) + 256
    identifiers = (ctypes.c_int * capacity)()
    count = LIBPROC.proc_listallpids(identifiers, ctypes.sizeof(identifiers))
    return [pid for pid in identifiers[:count] if pid > 1]


def read_process(pid):
    information = read_basic_information(pid)
    footprint = read_footprint(pid)
    if information is None or footprint is None:
        return None
    return Process(
        pid=pid,
        parent=information.parent,
        group=information.group,
        owner=information.owner,
        started=(information.start_seconds, information.start_microseconds),
        stopped=information.status == STOPPED_STATUS,
        path=read_path(pid),
        footprint=footprint,
    )


def read_processes():
    candidates = (read_process(pid) for pid in list_process_identifiers())
    return [process for process in candidates if process]


def still_runs(process):
    information = read_basic_information(process.pid)
    return information is not None and process.started == (
        information.start_seconds,
        information.start_microseconds,
    )


def signal_processes(processes, number):
    for process in processes:
        if still_runs(process):
            try:
                os.kill(process.pid, number)
            except ProcessLookupError:
                continue
