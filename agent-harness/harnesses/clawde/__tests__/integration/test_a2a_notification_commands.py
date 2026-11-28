import json
import subprocess


def test_cli_notify_inbox_and_acknowledgement_use_the_stable_pane(owned_fleet):
    def invoke(*arguments):
        result = subprocess.run(
            [
                "a2a",
                "--daemon",
                owned_fleet.endpoint,
                *arguments,
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    notification = invoke(
        "notify", "owned-pane", "clearance\nEnter C-c", "--sender", "Semiramis"
    )
    assert invoke("inbox", "owned-pane")["messages"] == [notification]
    assert invoke("inbox", "owned-pane")["messages"] == [notification]
    assert invoke("ack", "owned-pane", notification["id"])["acknowledged"] is True
    assert invoke("ack", "owned-pane", notification["id"])["acknowledged"] is True
    assert invoke("inbox", "owned-pane")["messages"] == []
    assert owned_fleet.target.commands == []
