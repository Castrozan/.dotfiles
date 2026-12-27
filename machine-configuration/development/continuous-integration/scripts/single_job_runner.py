import contextlib
import os
import secrets
import shlex
import shutil
import signal
import subprocess
from pathlib import Path

PASSED_THROUGH = ["USER", "LOGNAME", "LANG", "TMPDIR"]
POLL_SECONDS = 15
STOP_SECONDS = 30
LINUX_MACHINE = "chise"
LINUX_RUNNER_IMAGE = "ghcr.io/actions/actions-runner:latest"
LINUX_RUNNERS_DIRECTORY = "/var/tmp/ci-fallback"
LINUX_RUNNER_START = """
trap 'rm -rf "$RUNNER_DIRECTORY"' EXIT
mkdir -p "$RUNNER_DIRECTORY"
cp -r /home/runner/. "$RUNNER_DIRECTORY"
read -r ACTIONS_RUNNER_INPUT_JITCONFIG
export ACTIONS_RUNNER_INPUT_JITCONFIG
cat > "$ACTIONS_RUNNER_HOOK_JOB_STARTED"
chmod +x "$ACTIONS_RUNNER_HOOK_JOB_STARTED"
"$RUNNER_DIRECTORY/run.sh"
"""


def stop(process):
    for stop_signal in (signal.SIGINT, signal.SIGKILL):
        os.killpg(process.pid, stop_signal)
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(STOP_SECONDS)
            return


@contextlib.contextmanager
def on_this_mac(name, repository, configuration, state_directory):
    home = state_directory / "home"
    home.mkdir(parents=True, exist_ok=True)
    runner_root = state_directory / name
    runner_root.mkdir()
    inherited = {
        name: os.environ[name] for name in PASSED_THROUGH if name in os.environ
    }
    process = subprocess.Popen(
        ["/usr/bin/caffeinate", "-i", os.environ["FALLBACK_RUNNER"]],
        env={
            **inherited,
            "HOME": str(home),
            "PATH": os.environ["FALLBACK_JOB_PATH"],
            "CARGO_TARGET_DIR": str(state_directory / "target"),
            "RUNNER_ROOT": str(runner_root),
            "ACTIONS_RUNNER_INPUT_JITCONFIG": configuration,
            "ACTIONS_RUNNER_HOOK_JOB_STARTED": os.environ["FALLBACK_JOB_GUARD"],
            "FALLBACK_REPOSITORY": repository,
        },
        start_new_session=True,
    )
    try:
        yield process
    finally:
        if process.poll() is None:
            stop(process)
        shutil.rmtree(runner_root, ignore_errors=True)


def remove_linux_runner(name, runner_directory):
    stop_container = shlex.join(["docker", "rm", "--force", name])
    volume = f"{LINUX_RUNNERS_DIRECTORY}:{LINUX_RUNNERS_DIRECTORY}"
    delete_files = shlex.join(
        [
            *("docker", "run", "--rm", "--user", "root", "--volume", volume),
            *("--entrypoint", "rm", LINUX_RUNNER_IMAGE, "-rf", runner_directory),
        ]
    )
    subprocess.run(
        ["ssh", LINUX_MACHINE, f"{stop_container}; {delete_files}"], timeout=120
    )


@contextlib.contextmanager
def on_the_linux_machine(name, repository, configuration, _state_directory):
    runner_directory = f"{LINUX_RUNNERS_DIRECTORY}/{name}"
    environment = {
        "RUNNER_DIRECTORY": runner_directory,
        "RUNNER_ALLOW_RUNASROOT": "1",
        "ACTIONS_RUNNER_HOOK_JOB_STARTED": f"{runner_directory}/guard.sh",
        "FALLBACK_REPOSITORY": repository,
    }
    container = [
        *("docker", "run", "--rm", "--interactive", "--pull", "always"),
        *("--name", name, "--user", "root", "--entrypoint", "bash"),
        *("--volume", "/var/run/docker.sock:/var/run/docker.sock"),
        *("--volume", f"{LINUX_RUNNERS_DIRECTORY}:{LINUX_RUNNERS_DIRECTORY}"),
        *(f"--env={key}={value}" for key, value in environment.items()),
        *(LINUX_RUNNER_IMAGE, "-c", LINUX_RUNNER_START),
    ]
    process = subprocess.Popen(
        ["ssh", "-o", "BatchMode=yes", LINUX_MACHINE, shlex.join(container)],
        stdin=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        process.stdin.write(f"{configuration}\n")
        process.stdin.write(Path(os.environ["FALLBACK_JOB_GUARD"]).read_text())
        process.stdin.close()
        yield process
    finally:
        if process.poll() is None:
            stop(process)
            remove_linux_runner(name, runner_directory)


def wait_while_needed(process, still_needed):
    while True:
        try:
            process.wait(POLL_SECONDS)
            return
        except subprocess.TimeoutExpired:
            if not still_needed():
                return


def take_one_job(github, job_id, label, state_directory, start_runner):
    name = f"{os.environ['FALLBACK_MACHINE']}-runner-{secrets.token_hex(4)}"
    registration = github.register_single_job_runner(name, label)
    runner_id = registration["runner"]["id"]

    def still_needed():
        job = github.job(job_id)
        is_running_here = (
            job["status"] == "in_progress" and job["runner_id"] == runner_id
        )
        return (
            job["status"] == "queued" or is_running_here or github.is_busy(runner_id)
        )

    try:
        with start_runner(
            name, github.repository, registration["encoded_jit_config"], state_directory
        ) as process:
            wait_while_needed(process, still_needed)
    finally:
        github.remove_runner(runner_id)
