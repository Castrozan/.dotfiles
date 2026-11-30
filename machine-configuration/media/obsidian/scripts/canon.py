import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import yaml
from canon_graph import lookup
from canon_records import COLLECTION, InvalidCanon, PUBLISHED_REF
from canon_source import copy_for_graph, run, unpack_published
from canon_validation import load_collection


def check(vault):
    source = vault / COLLECTION
    records = load_collection(source)
    with tempfile.TemporaryDirectory(prefix="canon-check-") as temporary:
        root = Path(temporary)
        copy_for_graph(source, root / "tg.md")
        run(
            ["tg", "validate", "--vault", "tg.md", "--strict", "--frontmatter-edges"],
            root,
        )
    print(f"Validated {len(records)} canonical knowledge records.")


def lint(vault, filenames, scope):
    with tempfile.TemporaryDirectory(prefix="canon-lint-") as temporary:
        root = Path(temporary)
        unpack_published(vault, root / "published")
        rules = {
            re.escape(phrase).replace(r"\ ", " "): record.title
            for record in load_collection(root / "published").values()
            if record.status == "accepted" and (scope is None or scope == record.scope)
            for phrase in record.forbidden_aliases
        }
        if not rules:
            return
        style = root / "styles" / "Canon" / "Terms.yml"
        style.parent.mkdir(parents=True)
        style.write_text(
            yaml.safe_dump(
                {
                    "extends": "substitution",
                    "message": "Use %s instead of %s.",
                    "level": "error",
                    "ignorecase": True,
                    "swap": rules,
                }
            )
        )
        config = root / ".vale.ini"
        config.write_text(
            "StylesPath = styles\nMinAlertLevel = error\n[*.md]\nBasedOnStyles = Canon\n"
        )
        run(["vale", "--config", str(config), *map(str, filenames)], root)


def main():
    parser = argparse.ArgumentParser(prog="canon")
    parser.add_argument(
        "--vault",
        type=Path,
        default=Path(os.environ.get("OBSIDIAN_HOME") or (Path.home() / "vault")),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("refresh")
    search = commands.add_parser("lookup")
    search.add_argument("query")
    search.add_argument("--scope")
    search.add_argument("--depth", type=int, choices=range(3), default=2)
    prose = commands.add_parser("lint")
    prose.add_argument("files", nargs="+", type=Path)
    prose.add_argument("--scope", required=True)
    arguments = parser.parse_args()
    try:
        if arguments.command == "check":
            check(arguments.vault)
        elif arguments.command == "refresh":
            run(
                [
                    "git",
                    "fetch",
                    "--no-tags",
                    "origin",
                    f"refs/heads/master:{PUBLISHED_REF}",
                ],
                arguments.vault,
            )
        elif arguments.command == "lint":
            lint(
                arguments.vault,
                [path.resolve(strict=True) for path in arguments.files],
                arguments.scope,
            )
        else:
            result, status = lookup(
                arguments.vault, arguments.query, arguments.scope, arguments.depth
            )
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return status
    except (
        InvalidCanon,
        OSError,
        subprocess.TimeoutExpired,
        tarfile.TarError,
        ValueError,
    ) as error:
        print(f"canon: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
