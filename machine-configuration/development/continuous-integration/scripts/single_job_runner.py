import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

PASSED_THROUGH = ["USER", "LOGNAME", "LANG", "TMPDIR"]
POLL_SECONDS = 30
STOP_SECONDS = 30


def job_environment(state_directory, runner_root, repository, run_id, configuration):
    home = state_directory / "home"
    home.mkdir(parents=True, exist_ok=True)
    inherited = {
        name: os.environ[name] for name in PASSED_THROUGH if name in os.environ
    }
    return {
        **inherited,
        "HOME": str(home),
        "PATH": os.environ["FALLBACK_JOB_PATH"],
        "RUNNER_ROOT": str(runner_root),
        "ACTIONS_RUNNER_INPUT_JITCONFIG": configuration,
        "ACTIONS_RUNNER_HOOK_JOB_STARTED": os.environ["FALLBACK_JOB_GUARD"],
        "FALLBACK_REPOSITORY": repository,
        "FALLBACK_RUN": str(run_id),
    }


def stop(process):
    for stop_signal in (signal.SIGINT, signal.SIGKILL):
        os.killpg(process.pid, stop_signal)
        try:
            process.wait(STOP_SECONDS)
            return
        except subprocess.TimeoutExpired:
            continue


def wait_while_needed(process, still_needed):
    while True:
        try:
            process.wait(POLL_SECONDS)
            return
        except subprocess.TimeoutExpired:
            if not still_needed():
                return


def take_one_job(github, run_id, label, state_directory, still_needed):
    state_directory.mkdir(parents=True, exist_ok=True)
    runner_root = Path(tempfile.mkdtemp(prefix="runner-", dir=state_directory))
    registration = github.register_single_job_runner(
        f"{os.environ['FALLBACK_MACHINE']}-{runner_root.name}", label
    )
    try:
        process = subprocess.Popen(
            [
                "/usr/bin/caffeinate",
                "-i",
                "/usr/bin/nice",
                "-n",
                "10",
                os.environ["FALLBACK_RUNNER"],
            ],
            env=job_environment(
                state_directory,
                runner_root,
                github.repository,
                run_id,
                registration["encoded_jit_config"],
            ),
            start_new_session=True,
        )
        try:
            wait_while_needed(process, still_needed)
        finally:
            if process.poll() is None:
                stop(process)
    finally:
        github.remove_runner(registration["runner"]["id"])
        shutil.rmtree(runner_root, ignore_errors=True)
