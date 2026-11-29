import subprocess


def main() -> None:
    subprocess.run(
        [
            "wezterm",
            "start",
            "--class",
            "model-sheet",
            "--",
            "sh",
            "-c",
            "model-sheet | less",
        ]
    )


if __name__ == "__main__":
    main()
