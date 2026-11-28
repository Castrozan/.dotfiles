#!/usr/bin/env bash

_run_qml_unit_tests() {
	local qmlTestDirs
	qmlTestDirs=$(_discover_test_files "cross-platform" "*/__tests__/qml/run-qml-tests.sh")

	if [[ -z "$qmlTestDirs" ]]; then
		return 0
	fi

	echo "--- QML Unit Tests ---"
	local failedRunners=0
	for runner in $qmlTestDirs; do
		bash "$runner" || failedRunners=$((failedRunners + 1))
	done
	echo ""

	if [[ "$failedRunners" -gt 0 ]]; then
		echo "QML unit tests: $failedRunners runner(s) failed" >&2
		return 1
	fi
}
