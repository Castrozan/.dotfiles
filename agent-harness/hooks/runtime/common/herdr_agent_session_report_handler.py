#!/usr/bin/env python3

from __future__ import annotations

import os
import sys
import time

shared_common_hook_modules_directory = os.path.dirname(os.path.realpath(__file__))
if shared_common_hook_modules_directory not in sys.path:
    sys.path.insert(0, shared_common_hook_modules_directory)

from herdr_pane_report import (  # noqa: E402
    belongs_to_a_subagent,
    build_request,
    non_empty_string_or_none,
    report_source_for_agent,
    reported_agent_name,
    running_inside_a_herdr_pane,
    send_request_over_the_herdr_socket,
)

HERDR_REPORT_AGENT_SESSION_METHOD = "pane.report_agent_session"


def owned_by_the_clawde_supervisor() -> bool:
    return bool(os.environ.get("CLAWDE_AGENT_NAME"))


def build_report_agent_session_request(
    hook_input: dict, agent_name: str
) -> dict | None:
    agent_session_id = non_empty_string_or_none(hook_input.get("session_id"))
    if agent_session_id is None:
        return None
    report_source = report_source_for_agent(agent_name)
    request_parameters = {
        "pane_id": os.environ["HERDR_PANE_ID"],
        "source": report_source,
        "agent": agent_name,
        "seq": time.time_ns(),
        "agent_session_id": agent_session_id,
    }
    agent_session_path = non_empty_string_or_none(hook_input.get("transcript_path"))
    if agent_session_path is not None:
        request_parameters["agent_session_path"] = agent_session_path
    session_start_source = non_empty_string_or_none(hook_input.get("source"))
    if session_start_source is not None:
        request_parameters["session_start_source"] = session_start_source
    return build_request(
        HERDR_REPORT_AGENT_SESSION_METHOD, report_source, request_parameters
    )


def handle(hook_input: dict):
    if belongs_to_a_subagent(hook_input):
        return None
    if owned_by_the_clawde_supervisor():
        return None
    if not running_inside_a_herdr_pane():
        return None
    request = build_report_agent_session_request(hook_input, reported_agent_name())
    if request is None:
        return None
    try:
        send_request_over_the_herdr_socket(request)
    except OSError:
        return None
    return None
