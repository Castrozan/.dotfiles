from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

LOOKUP_TIMEOUT_SECONDS = 60
NOTHING_TO_DOWNLOAD = "nothing-to-download"
ALREADY_BUILT = "already-built"
NEVER_DOWNLOADED = ('("allowSubstitutes","")', r'\"allowSubstitutes\":false')
OUTPUT = re.compile(r'\("([^"]*)","(/nix/store/[^"]+)"')
INPUT_DERIVATION = re.compile(r'\("(/nix/store/[^"]+\.drv)",\[([^\]]*)\]\)')
OUTPUT_NAME = re.compile(r'"([^"]+)"')


def unbuilt_derivations(system_derivation: str) -> list[str]:
    wanted: dict[str, set[str]] = {}
    unbuilt: dict[str, None] = {}
    pending = [(system_derivation, frozenset({"out"}))]
    while pending:
        derivation, outputs = pending.pop()
        unseen = outputs - wanted.setdefault(derivation, set())
        if not unseen or derivation in unbuilt:
            continue
        wanted[derivation] |= unseen
        content = Path(derivation).read_text(errors="replace")
        declared_outputs, _, remainder = content.partition("],[")
        output_paths = dict(OUTPUT.findall(declared_outputs))
        if all(os.path.lexists(output_paths.get(name, "")) for name in unseen):
            continue
        unbuilt[derivation] = None
        pending.extend(
            (input_derivation, frozenset(OUTPUT_NAME.findall(names)))
            for input_derivation, names in INPUT_DERIVATION.findall(
                remainder.partition("],[")[0] + "]"
            )
        )
    return list(unbuilt)


def may_be_downloaded(derivation: str) -> bool:
    content = Path(derivation).read_text(errors="replace")
    return not any(marker in content for marker in NEVER_DOWNLOADED)


def main() -> int:
    unbuilt = unbuilt_derivations(sys.argv[1])
    if not unbuilt:
        print(ALREADY_BUILT)
        return 0
    downloadable = [
        derivation for derivation in unbuilt if may_be_downloaded(derivation)
    ]
    if not downloadable:
        print(NOTHING_TO_DOWNLOAD)
        return 0
    try:
        plan = subprocess.run(
            ["nix-store", "--realise", "--dry-run", *downloadable],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=LOOKUP_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("the binary caches are slow to answer; building anyway", file=sys.stderr)
        return 0
    if plan.returncode == 0 and "will be fetched" not in plan.stderr:
        print(NOTHING_TO_DOWNLOAD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
