#!/usr/bin/env bash

if [ "$GITHUB_REPOSITORY" = "$FALLBACK_REPOSITORY" ] &&
	[ "$GITHUB_RUN_ID" = "$FALLBACK_RUN" ] &&
	[ "$GITHUB_EVENT_NAME" = push ] &&
	[ "$GITHUB_REF" = refs/heads/main ]; then
	exit 0
fi

echo "This machine only runs the main job it was started for."
kill -KILL "$PPID"
