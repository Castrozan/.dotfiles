import subprocess


def main() -> None:
    subprocess.Popen(
        [
            "wezterm",
            "start",
            "--class",
            "model-sheet",
            "--",
            "model-sheet",
            "--chart",
        ]
    )


if __name__ == "__main__":
    main()
