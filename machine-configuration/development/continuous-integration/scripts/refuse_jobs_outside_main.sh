#!/usr/bin/env bash

if [ "$GITHUB_REPOSITORY" = "$FALLBACK_REPOSITORY" ] &&
	[ "$GITHUB_EVENT_NAME" = push ]; then
	case "$GITHUB_REF" in refs/heads/main | refs/tags/v*) exit 0 ;; esac
fi

echo "This machine only runs main and release jobs."
kill -KILL "$PPID"
