import os
import platform
import subprocess
import sys
from pathlib import Path

EVALUATOR_BY_SYSTEM = {
    ("Linux", "x86_64"): (
        "/nix/store/nwmg6g4n2fqzkyzrigkd9ypxsbl5dfdx-determinate-nix-3.25.0"
    ),
    ("Darwin", "arm64"): (
        "/nix/store/n51yvjwk9nrl7kxwz557k4cz4v39akbs-determinate-nix-3.25.0"
    ),
}
EVALUATOR_CACHE = "https://install.determinate.systems"
EVALUATOR_CACHE_KEY = (
    "cache.flakehub.com-3:hJuILl5sVK4iKm86JzgdXW12Y2Hwd5G07qKtHTOcDCM="
)
GARBAGE_COLLECTION_ROOT = Path("/nix/var/nix/gcroots/rebuild-parallel-evaluator")
EVALUATE_ON_EVERY_CORE = "0"
DOWNLOAD_TIMEOUT_SECONDS = 120


def is_retained(evaluator):
    return (
        GARBAGE_COLLECTION_ROOT.is_symlink()
        and str(GARBAGE_COLLECTION_ROOT.readlink()) == evaluator
        and Path(evaluator).is_dir()
    )


def download_and_retain(evaluator):
    subprocess.run(
        [
            "nix",
            "--extra-experimental-features",
            "nix-command",
            "build",
            "--max-jobs",
            "0",
            "--option",
            "extra-substituters",
            EVALUATOR_CACHE,
            "--option",
            "extra-trusted-public-keys",
            EVALUATOR_CACHE_KEY,
            "--out-link",
            str(GARBAGE_COLLECTION_ROOT),
            evaluator,
        ],
        stdout=subprocess.DEVNULL,
        timeout=DOWNLOAD_TIMEOUT_SECONDS,
        check=True,
    )


def evaluator_command(store):
    evaluator = EVALUATOR_BY_SYSTEM.get((platform.system(), platform.machine()))
    if evaluator is None:
        return ["nix"]
    try:
        if not is_retained(evaluator):
            download_and_retain(evaluator)
    except (OSError, subprocess.SubprocessError) as error:
        print(
            f"parallel evaluator unavailable, using the installed Nix: {error}",
            file=sys.stderr,
        )
        return ["nix"]
    return [
        f"{evaluator}/bin/nix",
        "--store",
        store,
        "--option",
        "eval-cores",
        EVALUATE_ON_EVERY_CORE,
    ]


def main():
    command = [*evaluator_command("daemon"), *sys.argv[1:]]
    os.execvp(command[0], command)


if __name__ == "__main__":
    main()
