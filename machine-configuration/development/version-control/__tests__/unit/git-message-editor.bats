#!/usr/bin/env bats

load '../../../../../repository/verification/helpers/bash-script-assertions'

@test "refuses when no terminal is attached" {
	assert_fails_with "no terminal is attached" "/repository/.git/COMMIT_EDITMSG"
}
