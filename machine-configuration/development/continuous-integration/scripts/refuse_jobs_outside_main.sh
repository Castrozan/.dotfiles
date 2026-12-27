#!/usr/bin/env bash

if [ "$GITHUB_REPOSITORY" = "$FALLBACK_REPOSITORY" ] &&
	[ "$GITHUB_EVENT_NAME" = push ] &&
	[ "$GITHUB_REF" = refs/heads/main ]; then
	exit 0
fi

echo "This machine only runs jobs pushed to main."
kill -KILL "$PPID"
