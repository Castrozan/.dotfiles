import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SIMULTANEOUS_JUDGEMENTS = 4
VERDICTS = {0: "allow", 1: "refuse"}
CONFIGURATION = ".config/fleet-kernel/config.json"


def private_home() -> str:
    home = tempfile.mkdtemp()
    with open(os.path.join(os.path.expanduser("~"), CONFIGURATION)) as live_file:
        configuration = json.load(live_file)
    configuration["state_directory"] = os.path.join(home, "state")
    private_path = os.path.join(home, CONFIGURATION)
    os.makedirs(os.path.dirname(private_path))
    with open(private_path, "w") as private_file:
        json.dump(configuration, private_file)
    return home


def judgement(kernel: str, environment: dict, line: str) -> dict:
    call = json.loads(line)
    command = call["tool_input"].get("command")
    if not isinstance(command, str):
        return {}
    completed = subprocess.run(
        [kernel, "command", call["cwd"]],
        input=command.encode("utf-8", "replace"),
        capture_output=True,
        close_fds=False,
        env=environment,
    )
    verdict = VERDICTS.get(completed.returncode, f"exit-{completed.returncode}")
    text = (completed.stdout + completed.stderr).decode("utf-8", "replace")
    if verdict == "allow" and not text:
        return {}
    return {"command-law": {"verdict": verdict, "text": text}}


def main() -> None:
    kernel = os.path.join(sys.argv[1], "fleet-kernel")
    environment = {**os.environ, "HOME": private_home()}
    with ThreadPoolExecutor(SIMULTANEOUS_JUDGEMENTS) as pool:
        judgements = pool.map(
            lambda line: judgement(kernel, environment, line), sys.stdin
        )
        for result in judgements:
            print(json.dumps(result))


if __name__ == "__main__":
    main()
