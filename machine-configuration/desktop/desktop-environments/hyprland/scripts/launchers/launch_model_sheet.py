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
            "model-sheet --chart | less -R",
        ]
    )


if __name__ == "__main__":
    main()
