import argparse
import json
import subprocess
import sys
import time


BETTERDISPLAY = "/Applications/BetterDisplay.app/Contents/MacOS/BetterDisplay"
DISPLAY_SELECTORS = ("-vendor=1507", "-model=46083", "-objectType=display")
DESIRED_MODE = {
    "resolution": {"width": 1920, "height": 1080},
    "hiDPI": True,
    "refreshRate": "144Hz",
}
DESIRED_PROTECTION = {"protectResolution": True, "protectRefreshRate": True}


def targets_are_absent(results):
    return bool(results) and all(
        result.get("issue", {}).get("code") == "noMatchingTarget" for result in results
    )


def parsed_response(completed):
    try:
        return json.loads(completed.stdout)
    except ValueError:
        completed.check_returncode()
        raise


def request(operation, selectors, *parameters, allow_absent=False, timeout=15):
    completed = subprocess.run(
        [BETTERDISPLAY, operation, *selectors, *parameters, "-json"],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    response = parsed_response(completed)
    results = response["results"]
    if allow_absent and targets_are_absent(results):
        return []
    completed.check_returncode()
    if response.get("summary", {}).get("outcome") != "allSucceeded" or not results:
        raise RuntimeError(f"BetterDisplay rejected {operation}: {response}")
    return results


def read_values(selectors, features, timeout=15):
    results = request(
        "get", selectors, *(f"-{feature}" for feature in features), timeout=timeout
    )
    values = {result["feature"]: result.get("value") for result in results}
    if set(values) != set(features) or len(results) != len(features):
        raise RuntimeError(f"Incomplete BetterDisplay state: {results}")
    return values


def verify_display_mode(selectors):
    for _ in range(20):
        observed_mode = read_values(selectors, DESIRED_MODE, timeout=1)
        if observed_mode == DESIRED_MODE:
            return
        time.sleep(0.25)
    raise RuntimeError(
        f"AOC did not enter 1920x1080 HiDPI at 144Hz: {observed_mode}; protection was not changed"
    )


def configure_display(display_uuid, reinitialize):
    selectors = (f"-UUID={display_uuid}", "-objectType=display")
    if reinitialize:
        request("perform", selectors, "-reinitialize")
    if read_values(selectors, DESIRED_MODE) != DESIRED_MODE:
        request(
            "set", selectors, "-resolution=1920x1080", "-hiDPI=on", "-refreshRate=144Hz"
        )
    verify_display_mode(selectors)
    request("set", selectors, "-protectResolution=on", "-protectRefreshRate=on")
    if read_values(selectors, DESIRED_PROTECTION) != DESIRED_PROTECTION:
        raise RuntimeError(
            "BetterDisplay did not enable AOC protection; check the Pro license"
        )
    print(
        f"AOC {display_uuid}: 1920x1080 HiDPI at 144Hz; resolution and refresh rate protected"
    )


def connected_display_records():
    for attempt in range(15):
        try:
            return request(
                "get", DISPLAY_SELECTORS, "-connected", allow_absent=True, timeout=1
            )
        except subprocess.TimeoutExpired:
            if attempt == 14:
                raise


def betterdisplay_is_running():
    probe = subprocess.run(
        ["/usr/bin/pgrep", "-x", "BetterDisplay"], capture_output=True, timeout=15
    )
    if probe.returncode not in (0, 1):
        probe.check_returncode()
    return probe.returncode == 0


def launch_betterdisplay_without_reopening_its_settings_window():
    if betterdisplay_is_running():
        return
    subprocess.run(
        ["/usr/bin/open", "-g", "-a", "/Applications/BetterDisplay.app"],
        check=True,
        timeout=15,
    )


def configure(reinitialize=False):
    launch_betterdisplay_without_reopening_its_settings_window()
    connections = connected_display_records()
    connected_displays = {
        result["target"]["UUID"]
        for result in connections
        if result.get("value") is True
    }
    if not connected_displays:
        print("No connected AOC Q27G4; saved profile is unchanged")
        return
    for display_uuid in sorted(connected_displays):
        configure_display(display_uuid, reinitialize)


def main():
    parser = argparse.ArgumentParser(
        description="Apply the managed AOC Q27G4 HiDPI profile"
    )
    parser.add_argument("--reinitialize", action="store_true")
    arguments = parser.parse_args()
    try:
        configure(arguments.reinitialize)
    except (
        OSError,
        ValueError,
        KeyError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as error:
        print(f"AOC profile failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
