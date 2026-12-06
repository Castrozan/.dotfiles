import json
import subprocess
from unittest.mock import Mock

import pytest

import pipewire_alsa_recovery as recovery


def journal_entry(timestamp, process_id="123", device="front:4p"):
    return json.dumps(
        {
            "MESSAGE": (
                f"spa.alsa: {device}: (62 suppressed) "
                "snd_pcm_avail after recover: Broken pipe"
            ),
            "_PID": process_id,
            "__MONOTONIC_TIMESTAMP": str(int(timestamp * 1_000_000)),
        }
    )


def failure(timestamp, process_id="123", device="front:4p"):
    return recovery.parse_failure(journal_entry(timestamp, process_id, device))


def test_transient_and_repeated_identical_errors_do_not_restart_audio():
    policy = recovery.RecoveryPolicy()
    for timestamp in [100, 100, 100, 100.1, 100.2, 100.3, 111]:
        assert not policy.should_recover(failure(timestamp), timestamp)


def test_errors_from_distinct_devices_and_processes_are_not_combined():
    policy = recovery.RecoveryPolicy()
    assert not policy.should_recover(failure(100), 100)
    assert not policy.should_recover(failure(102, device="front:5p"), 102)
    assert not policy.should_recover(failure(104, process_id="456"), 104)
    assert not policy.should_recover(failure(106), 106)
    assert policy.should_recover(failure(108), 108)


@pytest.mark.parametrize("timestamp", [89, 101])
def test_old_or_future_journal_entries_do_not_trigger_recovery(timestamp):
    policy = recovery.RecoveryPolicy()
    for _ in range(4):
        assert not policy.should_recover(failure(timestamp), 100)
    assert not policy.failures


def test_recovery_cooldown_requires_fresh_failures_after_one_minute():
    policy = recovery.RecoveryPolicy()
    for timestamp in [100, 102, 104]:
        policy.should_recover(failure(timestamp), timestamp)
    for timestamp in [106, 108, 110, 163]:
        assert not policy.should_recover(failure(timestamp), timestamp)
    assert not policy.should_recover(failure(164), 164)
    assert not policy.should_recover(failure(166), 166)
    assert policy.should_recover(failure(168), 168)


def test_retained_error_history_is_bounded():
    policy = recovery.RecoveryPolicy()
    for process_id in range(1000):
        policy.should_recover(failure(100, str(process_id)), 100)
    assert len(policy.failures) == 32


RESET_COMMAND = ["sudo", "-n", "reset-usb-sound-card"]
RESTART_COMMAND = [
    "systemctl",
    "--user",
    "restart",
    "pipewire.service",
    "pipewire-pulse.service",
    "wireplumber.service",
]


def run_recovery(
    monkeypatch,
    escalation,
    reset_command=RESET_COMMAND,
    reset_exit=0,
    device="front:0p",
):
    def fake_run(command, **_):
        if command[:2] == ["systemctl", "--user"] and command[2] == "show":
            return subprocess.CompletedProcess(command, 0, stdout="123\n")
        if command[: len(reset_command)] == reset_command and reset_command:
            return subprocess.CompletedProcess(command, reset_exit)
        return subprocess.CompletedProcess(command, 0)

    run = Mock(side_effect=fake_run)
    monkeypatch.setattr(recovery.subprocess, "run", run)
    recovery.recover_audio(failure(100, device=device), escalation, reset_command)
    return [call.args[0] for call in run.call_args_list]


def test_first_recovery_resets_the_sound_card_without_restarting_audio(monkeypatch):
    commands = run_recovery(monkeypatch, 0)
    assert commands[0][-1] == "pipewire.service"
    assert commands[1:] == [[*RESET_COMMAND, "0"]]


def test_failing_reset_falls_back_to_restarting_audio(monkeypatch):
    commands = run_recovery(monkeypatch, 0, reset_exit=69)
    assert commands[1:] == [[*RESET_COMMAND, "0"], RESTART_COMMAND]


@pytest.mark.parametrize("escalation", [1, 3, 5, 101])
def test_odd_escalation_restarts_audio_without_resetting(monkeypatch, escalation):
    commands = run_recovery(monkeypatch, escalation)
    assert commands[1:] == [RESTART_COMMAND]


@pytest.mark.parametrize(
    ("device", "reset_command"),
    [("front", RESET_COMMAND), ("front:0p", [])],
)
def test_unresettable_card_falls_back_to_restarting_audio(
    monkeypatch, device, reset_command
):
    commands = run_recovery(monkeypatch, 0, reset_command, device=device)
    assert commands[1:] == [RESTART_COMMAND]


def test_recovery_restarts_the_verified_audio_services(monkeypatch):
    commands = run_recovery(monkeypatch, 1)
    assert commands[0][-1] == "pipewire.service"
    assert commands[1] == RESTART_COMMAND


def test_restart_allows_twenty_seconds(monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(recovery.subprocess, "run", run)
    recovery.restart_audio()
    assert run.call_args.kwargs["timeout"] == 20


def test_cooldown_doubles_per_consecutive_recovery_and_stays_capped():
    policy = recovery.RecoveryPolicy()
    now = 1000.0
    previous = 0
    for step in range(40):
        policy.escalate(now)
        assert policy.escalation == step
        assert policy.cooldown == min(60 * 2**step, 1800)
        assert policy.cooldown >= previous
        assert policy.next_recovery_time == now + policy.cooldown
        previous = policy.cooldown
        now = policy.next_recovery_time + 5


@pytest.mark.parametrize("streak", range(1, 8))
def test_streak_resets_after_a_quiet_gap(streak):
    policy = recovery.RecoveryPolicy()
    now = 1000.0
    for _ in range(streak):
        policy.escalate(now)
        now = policy.next_recovery_time + 5
    quiet_gap = policy.cooldown + 1
    policy.escalate(policy.next_recovery_time + quiet_gap)
    assert policy.escalation == 0
    assert policy.cooldown == 60


def test_recovery_soon_after_cooldown_continues_the_streak():
    policy = recovery.RecoveryPolicy()
    policy.escalate(1000)
    policy.escalate(policy.next_recovery_time + policy.cooldown)
    assert policy.escalation == 1


def test_recorded_failure_stream_triggers_one_recovery(monkeypatch):
    recover = Mock()
    monkeypatch.setattr(recovery, "recover_audio", recover)
    monkeypatch.setattr(recovery.time, "monotonic", lambda: 106)
    recovery.monitor_failures(
        [
            "invalid",
            *(journal_entry(timestamp) for timestamp in [100, 102, 104, 106]),
        ],
        RESET_COMMAND,
    )
    recover.assert_called_once_with(failure(104), 0, RESET_COMMAND)
