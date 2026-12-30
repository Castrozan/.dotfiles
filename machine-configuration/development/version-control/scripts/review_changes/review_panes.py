import json
import os
import shlex
from pathlib import Path
from typing import Protocol

from review_command_runner import run_command

LAZYGIT_PERCENTAGE_OF_REVIEW_TAB = 65


class ReviewPanes(Protocol):
    def open_review_tab(
        self, label: str, description_file: Path | None
    ) -> str | None: ...

    def close(self, pane_identifier: str) -> None: ...


class RexReviewPanes:
    def __init__(self, review_block: str) -> None:
        self.review_block = review_block

    def open_review_tab(self, label: str, description_file: Path | None) -> str | None:
        neighbour_command = (
            ["less", str(description_file)] if description_file else ["cat"]
        )
        new_window = run_command(
            ["rex", "window", "new", label, "--json", "--", *neighbour_command]
        )
        if new_window.returncode != 0:
            return None
        neighbour_block = json.loads(new_window.stdout)["block_ids"][0]
        run_command(["rex", "block", "zoom", self.review_block, "--off"])
        run_command(
            [
                "rex",
                "block",
                "move",
                self.review_block,
                "left",
                neighbour_block,
                "--ratio",
                str(LAZYGIT_PERCENTAGE_OF_REVIEW_TAB),
            ]
        )
        run_command(["rex", "block", "focus", self.review_block])
        if description_file:
            return neighbour_block
        self.close(neighbour_block)
        return None

    def close(self, pane_identifier: str) -> None:
        run_command(["rex", "block", "close", pane_identifier])


class HerdrReviewPanes:
    def __init__(self, review_pane: str) -> None:
        self.review_pane = review_pane

    def open_review_tab(self, label: str, description_file: Path | None) -> str | None:
        run_command(["herdr", "pane", "zoom", self.review_pane, "--off"])
        run_command(
            ["herdr", "pane", "move", self.review_pane, "--new-tab"]
            + ["--label", label, "--focus"]
        )
        if description_file is None:
            return None
        split_result = run_command(
            ["herdr", "pane", "split", self.review_pane, "--direction", "right"]
            + ["--ratio", str(LAZYGIT_PERCENTAGE_OF_REVIEW_TAB / 100), "--no-focus"]
            + ["--cwd", str(description_file.parent)]
        )
        if split_result.returncode != 0:
            return None
        description_pane = json.loads(split_result.stdout)["result"]["pane"]["pane_id"]
        run_command(
            ["herdr", "pane", "run", description_pane]
            + [shlex.join(["less", description_file.name])]
        )
        return description_pane

    def close(self, pane_identifier: str) -> None:
        run_command(["herdr", "pane", "close", pane_identifier])


def current_review_panes() -> ReviewPanes | None:
    if review_block := os.environ.get("REX_BLOCK"):
        return RexReviewPanes(review_block)
    if review_pane := os.environ.get("HERDR_PANE_ID"):
        return HerdrReviewPanes(review_pane)
    return None
