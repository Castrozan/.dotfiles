import subprocess
from pathlib import Path

WORK_MODE_SCRIPT = Path(__file__).parents[2] / "scripts" / "work-mode.sh"


def work_mode(home: Path, command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(WORK_MODE_SCRIPT), command],
        env={
            "HOME": str(home),
            "PATH": "/usr/bin:/bin",
            "HAMMERSPOON_COMMAND": "false",
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_work_is_blocked_until_switched_on_and_again_after_switching_off(tmp_path):
    assert work_mode(tmp_path, "require").returncode == 1
    work_mode(tmp_path, "on")
    assert work_mode(tmp_path, "require").returncode == 0
    assert work_mode(tmp_path, "status").stdout == "on\n"
    work_mode(tmp_path, "off")
    assert work_mode(tmp_path, "require").returncode == 1
    assert work_mode(tmp_path, "status").stdout == "off\n"
