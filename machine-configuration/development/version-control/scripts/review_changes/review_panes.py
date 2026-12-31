import json
import os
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


def current_review_panes() -> ReviewPanes | None:
    if review_block := os.environ.get("REX_BLOCK"):
        return RexReviewPanes(review_block)
    return None
