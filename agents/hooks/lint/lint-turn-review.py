#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

hook_script_directory = Path(__file__).resolve().parent
shared_common_hook_modules_directory = hook_script_directory.parent / "common"
for importable_directory in (
    hook_script_directory,
    shared_common_hook_modules_directory,
):
    importable_directory_string = str(importable_directory)
    if importable_directory.is_dir() and importable_directory_string not in sys.path:
        sys.path.insert(0, importable_directory_string)

from hook_dispatch import read_hook_input_or_exit  # noqa: E402
from lint_turn_review_handler import handle  # noqa: E402


def main() -> None:
    hook_input = read_hook_input_or_exit()
    if hook_input.get("hook_event_name", "") not in ("Stop", "SubagentStop"):
        sys.exit(0)
    result = handle(hook_input)
    if result is not None and result.system_message:
        print(json.dumps({"continue": True, "systemMessage": result.system_message}))
    sys.exit(0)


if __name__ == "__main__":
    main()
