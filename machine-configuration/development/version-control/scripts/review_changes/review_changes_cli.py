import signal
import sys
from pathlib import Path

from agent_replies import latest_request_links_in_active_agent
from forge_review import review_on_forge
from request_links import RequestLink, origin_repository
from review_command_runner import ReviewTargetError, run_command
from review_session import review_in_lazygit
from review_target import resolve_review_target

TERMINATING_SIGNALS = (signal.SIGHUP, signal.SIGTERM)


def exit_through_cleanup(signal_number: int, _frame) -> None:
    for terminating_signal in TERMINATING_SIGNALS:
        signal.signal(terminating_signal, signal.SIG_IGN)
    raise SystemExit(128 + signal_number)


def route_terminating_signals_through_cleanup() -> None:
    for terminating_signal in TERMINATING_SIGNALS:
        signal.signal(terminating_signal, exit_through_cleanup)


def list_other_detected_requests(detected_requests: list[RequestLink]) -> None:
    other_references = [
        detected_request.reference for detected_request in detected_requests[1:]
    ]
    if not other_references:
        return
    print(f"Also named by the agent, pick by number: {', '.join(other_references)}")


def prompt_for_target(detected_requests: list[RequestLink]) -> str:
    current_branch = run_command(["git", "branch", "--show-current"]).stdout.strip()
    current_repository = origin_repository(Path.cwd())
    repository_hint = (
        f" in {current_repository.project_path}" if current_repository else ""
    )
    default_target = (
        detected_requests[0].reference if detected_requests else current_branch
    )
    default_hint = f" [{default_target}]" if default_target else ""
    list_other_detected_requests(detected_requests)
    return input(f"MR/PR number, link or branch{repository_hint}{default_hint}: ")


def review(arguments: list[str]) -> None:
    if arguments[:1] == ["--forge-review"]:
        web_url, source_branch = arguments[1:3]
        review_on_forge(web_url, source_branch)
        return
    detected_requests = [] if arguments else latest_request_links_in_active_agent()
    raw_target = arguments[0] if arguments else prompt_for_target(detected_requests)
    print("Fetching the review...", flush=True)
    review_in_lazygit(resolve_review_target(raw_target, detected_requests))


def main(arguments: list[str]) -> int:
    route_terminating_signals_through_cleanup()
    try:
        review(arguments)
    except ReviewTargetError as error:
        print(f"review-changes: {error}", file=sys.stderr)
        input("Press Enter to close")
        return 1
    return 0


if __name__ == "__main__":
    from machine_status.feature_events import observe

    arguments = sys.argv[1:]
    feature = (
        "review.forge" if arguments[:1] == ["--forge-review"] else "review.session"
    )
    sys.exit(observe(feature, lambda: main(arguments)))
