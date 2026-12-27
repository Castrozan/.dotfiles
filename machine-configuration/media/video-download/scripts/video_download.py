import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from yt_dlp import parse_options

DOWNLOADER = os.environ["VIDEO_DOWNLOADER"]
SIMULTANEOUS_VIDEOS = 8
FRAGMENT_ARGUMENTS = ["--concurrent-fragments", "8"]
BATCH_FLAGS = ("-a", "--batch-file")
ORDERED_ACROSS_VIDEOS = ("--max-downloads", "--autonumber-start", "%(autonumber")


def names_batch_file(argument):
    return argument.startswith(("-a", "--batch-file"))


def looks_like_video(argument):
    return argument.startswith(("http://", "https://", "ytsearch"))


def may_hold_several_videos(arguments):
    return (
        any(names_batch_file(argument) for argument in arguments)
        or sum(looks_like_video(argument) for argument in arguments) > 1
    )


def depends_on_video_order(arguments):
    return any(
        marker in argument for argument in arguments for marker in ORDERED_ACROSS_VIDEOS
    )


def without_videos(arguments, videos):
    kept = []
    skip_batch_path = False
    for argument in arguments:
        if skip_batch_path:
            skip_batch_path = False
        elif argument in BATCH_FLAGS:
            skip_batch_path = True
        elif not names_batch_file(argument) and argument not in ("--", *videos):
            kept.append(argument)
    return kept


def download(options, video):
    return subprocess.run(
        [DOWNLOADER, *FRAGMENT_ARGUMENTS, *options, "--", video],
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )


def download_together(options, videos):
    failures = []
    with ThreadPoolExecutor(SIMULTANEOUS_VIDEOS) as pool:
        for finished in pool.map(lambda video: download(options, video), videos):
            sys.stdout.buffer.write(finished.stdout)
            sys.stdout.buffer.flush()
            sys.stderr.buffer.write(finished.stderr)
            sys.stderr.buffer.flush()
            failures.append(finished.returncode)
    return max(failures)


def main():
    arguments = sys.argv[1:]
    if may_hold_several_videos(arguments) and not depends_on_video_order(arguments):
        videos = list(dict.fromkeys(parse_options(arguments).urls))
        if len(videos) > 1:
            sys.exit(download_together(without_videos(arguments, videos), videos))
        arguments = [*without_videos(arguments, videos), "--", *videos]
    os.execv(DOWNLOADER, [DOWNLOADER, *FRAGMENT_ARGUMENTS, *arguments])


if __name__ == "__main__":
    main()
