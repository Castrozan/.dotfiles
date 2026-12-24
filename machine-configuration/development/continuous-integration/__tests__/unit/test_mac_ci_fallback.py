import mac_ci_fallback
import pytest
import single_job_runner


class GitHubWithoutMacs:
    repository = "owner/project"

    def __init__(self, event="push", branch="main", succeeds_on=None):
        self.attempt = 1
        self.event = event
        self.branch = branch
        self.succeeds_on = succeeds_on
        self.waiting_here = 0
        self.newest_run = 7

    def run(self, run_id):
        finished = "success" if self.attempt == self.succeeds_on else "failure"
        return {
            "id": run_id,
            "workflow_id": 1,
            "event": self.event,
            "head_branch": self.branch,
            "run_attempt": self.attempt,
            "status": "queued" if self.waiting_here else "completed",
            "conclusion": None if self.waiting_here else finished,
            "html_url": "https://example.invalid/run",
        }

    def newest_push_to_main(self, workflow_id):
        return self.run(self.newest_run)

    def jobs(self, run_id):
        return [{"status": "queued", "labels": [f"main-fallback-{run_id}"]}]

    def retry_failed_jobs(self, run_id):
        self.attempt += 1
        if self.attempt > 3:
            self.waiting_here = 2


@pytest.fixture
def jobs_taken_here(monkeypatch):
    attempts = []

    def take_one_job(github, *_):
        attempts.append(github.attempt)
        github.waiting_here -= 1

    monkeypatch.setattr(single_job_runner, "take_one_job", take_one_job)
    return attempts


def test_this_machine_takes_every_waiting_job_only_from_the_fourth_try(
    jobs_taken_here, tmp_path
):
    github = GitHubWithoutMacs(succeeds_on=4)
    assert mac_ci_fallback.unblock(github, 7, tmp_path)
    assert jobs_taken_here == [4, 4]


def test_a_retry_that_passes_on_github_never_reaches_this_machine(
    jobs_taken_here, tmp_path
):
    github = GitHubWithoutMacs(succeeds_on=3)
    assert mac_ci_fallback.unblock(github, 7, tmp_path)
    assert github.attempt == 3
    assert jobs_taken_here == []


def test_a_failure_here_is_reported_and_not_retried(jobs_taken_here, tmp_path):
    github = GitHubWithoutMacs()
    assert not mac_ci_fallback.unblock(github, 7, tmp_path)
    assert github.attempt == 4


def test_a_fourth_try_already_waiting_is_served_without_another_retry(
    jobs_taken_here, tmp_path
):
    github = GitHubWithoutMacs(succeeds_on=4)
    github.attempt = 4
    github.waiting_here = 1
    assert mac_ci_fallback.unblock(github, 7, tmp_path)
    assert jobs_taken_here == [4]


def test_a_run_that_already_failed_four_tries_gets_one_more_here(
    jobs_taken_here, tmp_path
):
    github = GitHubWithoutMacs(succeeds_on=5)
    github.attempt = 4
    assert mac_ci_fallback.unblock(github, 7, tmp_path)
    assert jobs_taken_here == [5, 5]


def test_a_run_replaced_by_a_newer_push_is_never_retried(tmp_path):
    github = GitHubWithoutMacs()
    github.newest_run = 8
    with pytest.raises(SystemExit, match="would cancel the newer push"):
        mac_ci_fallback.unblock(github, 7, tmp_path)
    assert github.attempt == 1


class GitHubWithOneBlockedJob(GitHubWithoutMacs):
    def __init__(self, conclusion, never_got_a_machine):
        super().__init__(succeeds_on=4)
        self.job_conclusion = conclusion
        self.no_machine = never_got_a_machine

    def jobs(self, run_id):
        return [{**super().jobs(run_id)[0], "conclusion": self.job_conclusion}]

    def never_got_a_machine(self, job):
        return self.no_machine


@pytest.mark.parametrize(
    ("plugged_in", "expected_tries", "expected_jobs_here"),
    [(True, [2, 3, 4, 4], [4, 4]), (False, [2, 3, 3, 3], [])],
)
def test_a_run_no_machine_took_moves_one_try_per_event_and_ends_here_on_power(
    plugged_in,
    expected_tries,
    expected_jobs_here,
    jobs_taken_here,
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(mac_ci_fallback, "this_mac_is_plugged_in", lambda: plugged_in)
    github = GitHubWithOneBlockedJob("cancelled", never_got_a_machine=True)
    tries = []
    for _ in range(4):
        mac_ci_fallback.advance(github, 7, tmp_path)
        tries.append(github.attempt)
    assert tries == expected_tries
    assert jobs_taken_here == expected_jobs_here


@pytest.mark.parametrize("conclusion", ["failure", "cancelled"])
def test_a_real_failure_or_a_cancelled_job_is_left_alone(
    conclusion, jobs_taken_here, tmp_path
):
    github = GitHubWithOneBlockedJob(conclusion, never_got_a_machine=False)
    mac_ci_fallback.advance(github, 7, tmp_path)
    assert github.attempt == 1


@pytest.mark.parametrize(
    ("event", "branch"), [("pull_request", "main"), ("push", "feature")]
)
def test_anything_but_a_push_to_main_is_refused_before_any_retry(
    event, branch, tmp_path
):
    github = GitHubWithoutMacs(event=event, branch=branch)
    with pytest.raises(SystemExit, match="only serves pushes to main"):
        mac_ci_fallback.unblock(github, 7, tmp_path)
    assert github.attempt == 1
