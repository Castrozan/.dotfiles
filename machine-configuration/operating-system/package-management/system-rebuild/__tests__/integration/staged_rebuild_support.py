import json
import os
import shutil
import sys
from pathlib import Path

import staged_native_library_fixture as native_fixtures

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts/nixos-staged-rebuild"
SOURCE_PATH = "/nix/store/00000000000000000000000000000000-public-source"
PRIVATE_PATH = "/nix/store/11111111111111111111111111111111-private-source"
SYSTEM_PATH = "/nix/store/22222222222222222222222222222222-nixos-system-fixture"
CACHED_DEVENV_PATH = "/nix/store/66666666666666666666666666666666-devenv-fixture"


def write_nix_client_fixture(directory):
    native = directory / "fake-nix"
    native.write_text(
        f"""#!{sys.executable}
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

arguments = sys.argv[1:]
directory = Path(os.environ["TEST_PHASE_DIRECTORY"])
with (directory / "commands").open("a") as events:
    events.write(json.dumps({{"command": Path(sys.argv[0]).name, "arguments": arguments, "pid": os.getpid(), "gc": [os.environ.get("GC_INITIAL_HEAP_SIZE"), os.environ.get("GC_FREE_SPACE_DIVISOR")]}}) + "\\n")
if "archive" in arguments:
    if os.environ.get("TEST_ARCHIVE_HOLD") == "1":
        (directory / "archive-pid").write_text(str(os.getpid()))
        worker = "import os, signal, time; from pathlib import Path; signal.signal(signal.SIGTERM, signal.SIG_IGN); directory=Path(os.environ['TEST_PHASE_DIRECTORY']); (directory/'archive-descendant-started').touch(); " + "\\nwhile not (directory/'release-descendant').exists(): time.sleep(0.01)"
        subprocess.run([sys.executable, "-c", worker], close_fds=True)
    reference = arguments[-1]
    if "dotfiles" in reference:
        nested = {{"path": "/nix/store/33333333333333333333333333333333-nested-source", "inputs": {{}}}}
        inputs = {{"dependencies": {{"inputs": {{"nested": nested}}}}}} if os.environ.get("TEST_RELATIVE_INPUTS") == "1" else {{"nested": nested}}
        print(json.dumps({{"path": {SOURCE_PATH!r}, "inputs": inputs}}))
    else:
        if os.environ.get("TEST_REQUIRE_PUBLIC_ROOT") == "1" and not (directory / "prefetch-public/sources").is_symlink():
            raise SystemExit("public sources were unrooted during private prefetch")
        print(json.dumps({{"path": {PRIVATE_PATH!r}, "inputs": {{"dotfiles": {{"path": {SOURCE_PATH!r}, "inputs": {{}}}}}}}}))
elif "eval" in arguments and arguments[-1].endswith(".devenv.binaryCache"):
    print(json.dumps({{"storePath": {CACHED_DEVENV_PATH!r}, "narHash": "sha256:" + "0" * 52, "cacheUrl": "https://devenv.cachix.org", "publicKey": "devenv.cachix.org-1:fixture"}}))
elif "--query" in arguments and "--hash" in arguments:
    print("sha256:" + ("1" if os.environ.get("TEST_CACHED_DEVENV_HASH_FAILURE") else "0") * 52)
elif "eval" in arguments and "--json" in arguments:
    print(json.dumps(["/nix/store/44444444444444444444444444444444-component.drv"]))
elif "eval" in arguments:
    (directory / "eval-pid").write_text(str(os.getpid()))
    if os.environ.get("TEST_REWRITE_REQUEST"):
        request_path = Path(os.environ["TEST_REWRITE_REQUEST"])
        request = json.loads(request_path.read_text())
        request["arguments"][0] = "switch"
        request_path.write_text(json.dumps(request))
    if os.environ.get("TEST_EVAL_HOLD") == "1":
        worker = "import os, signal, time; from pathlib import Path; signal.signal(signal.SIGTERM, signal.SIG_IGN); directory=Path(os.environ['TEST_PHASE_DIRECTORY']); (directory/'descendant-started').touch(); " + "\\nwhile not (directory/'release-descendant').exists(): time.sleep(0.01)"
        subprocess.run([sys.executable, "-c", worker], close_fds=True)
    if os.environ.get("TEST_NATIVE_IFD_POLICY"):
        policy = os.environ["TEST_NATIVE_IFD_POLICY"]
        for position, argument in enumerate(arguments):
            if argument == "--option" and arguments[position + 1] == "allow-import-from-derivation":
                policy = arguments[position + 2]
        if policy == "false":
            raise SystemExit(42)
    if os.environ.get("TEST_EVAL_FAILURE"):
        raise SystemExit(int(os.environ["TEST_EVAL_FAILURE"]))
    print("/nix/store/44444444444444444444444444444444-system.drv")
elif "--realise" in arguments:
    root = Path(arguments[arguments.index("--add-root") + 1])
    if arguments[arguments.index("--realise") + 1] != "/nix/store/44444444444444444444444444444444-system.drv":
        sources = arguments[arguments.index("--realise") + 1:arguments.index("--add-root")]
        for index, source in enumerate(sources):
            source_root = root if index == 0 else root.with_name(root.name + "-" + str(index + 1))
            source_root.symlink_to(source)
            print(source)
        raise SystemExit(0)
    evaluated_process = int((directory / "eval-pid").read_text())
    try:
        os.kill(evaluated_process, 0)
    except ProcessLookupError:
        pass
    else:
        raise SystemExit("evaluation client still owns its heap during realization")
    if os.environ.get("TEST_REALISE_FAILURE"):
        raise SystemExit(int(os.environ["TEST_REALISE_FAILURE"]))
    root = Path(arguments[arguments.index("--add-root") + 1])
    root.symlink_to({SYSTEM_PATH!r})
    print({SYSTEM_PATH!r})
else:
    raise SystemExit("unexpected Nix operation")
"""
    )
    native.chmod(0o755)
    for name in ("nix", "nix-store"):
        (directory / name).symlink_to(native)


TIME_FIXTURE_BODY = r"""
format_string=$2
shift 2
output_path=""
if [[ "${1:-}" == --quiet ]]; then
    output_path=$3
    shift 3
fi
"$@"
exit_status=$?
format_string=${format_string//\%e/0.00}
format_string=${format_string//\%M/0}
format_string=${format_string//\%x/$exit_status}
if [[ -n "$output_path" ]]; then
    echo "$format_string" > "$output_path"
else
    echo "$format_string" >&2
fi
exit "$exit_status"
"""


def write_time_fixture(directory):
    timer = directory / "time"
    timer.write_text(f"#!{shutil.which('bash')}\n{TIME_FIXTURE_BODY}")
    timer.chmod(0o755)
    return timer


def write_timeout_fixture(directory):
    timeout = directory / "timeout"
    timeout.write_text(
        f"#!{shutil.which('bash')}\n"
        'while [[ "${1:-}" == --* ]]; do shift; done\n'
        "shift\n"
        'exec "$@"\n'
    )
    timeout.chmod(0o755)
    return timeout


def write_build_everything_fixture(directory):
    build_everything = directory / "build-everything"
    build_everything.write_text(f'#!{shutil.which("bash")}\nshift\nexec "$@"\n')
    build_everything.chmod(0o755)
    return build_everything


def build_staged_environment(managed_environment, directory):
    write_nix_client_fixture(directory)
    systemctl = directory / "systemctl"
    systemctl.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "with (Path(os.environ['TEST_PHASE_DIRECTORY']) / 'systemctl-events').open('a') as events:\n"
        "    events.write(json.dumps(sys.argv[1:]) + '\\n')\n"
    )
    systemctl.chmod(0o755)
    library = native_fixtures.write_native_library_fixture(directory)
    activation = native_fixtures.write_rollback_activation_fixture(directory)
    timer = write_time_fixture(directory)
    write_timeout_fixture(directory)
    return {
        **managed_environment,
        "BASH_ENV": "/dev/null",
        "PATH": f"{directory}:{os.environ['PATH']}",
        "PYTHONPATH": str(library),
        "PYTHONNOUSERSITE": "true",
        "REBUILD_COMMAND_TIME": str(timer),
        "ROLLBACK_ACTIVATION": str(activation),
        "REFUSE_KNOWN_BUILD_FAILURES": str(write_build_everything_fixture(directory)),
        "NIXOS_STAGED_REBUILD_PYTHON": sys.executable,
        "NIXOS_STAGED_REBUILD_SCRIPTS": str(SCRIPTS),
        "TEST_PHASE_DIRECTORY": str(directory),
        "TEST_NATIVE_LOG": str(directory / "native-events"),
        "REBUILD_SOURCE_ROOTS_DIRECTORY": str(directory / "persistent-source-roots"),
    }


def write_prepared_request(directory, action="switch", extra_arguments=()):
    request = directory / "request.json"
    request.write_text(
        json.dumps(
            {
                "arguments": [
                    action,
                    "--flake",
                    f"path:{PRIVATE_PATH}#chise",
                    "--override-input",
                    "dotfiles",
                    f"path:{SOURCE_PATH}",
                    *extra_arguments,
                ],
                "sources": [PRIVATE_PATH, SOURCE_PATH],
            }
        )
    )
    return request


def read_events(directory, name="commands"):
    path = directory / name
    return (
        [json.loads(line) for line in path.read_text().splitlines()]
        if path.exists()
        else []
    )
