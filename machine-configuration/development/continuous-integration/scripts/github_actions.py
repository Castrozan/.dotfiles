import json
import subprocess

RUNNER_GROUP_OF_PERSONAL_REPOSITORIES = 1
REQUEST_TIMEOUT_SECONDS = 60


class GitHubActions:
    def __init__(self, repository):
        self.repository = repository

    def request(self, path, method="GET", body=None):
        command = ["gh", "api", "--method", method, f"repos/{self.repository}/{path}"]
        if body is not None:
            command += ["--input", "-"]
        answer = subprocess.run(
            command,
            input=None if body is None else json.dumps(body),
            stdout=subprocess.PIPE,
            text=True,
            check=True,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        return json.loads(answer.stdout) if answer.stdout.strip() else {}

    def job(self, job_id):
        return self.request(f"actions/jobs/{job_id}")

    def is_pushed_to_main(self, job):
        run = self.request(f"actions/runs/{job['run_id']}")
        return (
            run["event"] == "push"
            and run["head_branch"] == "main"
            and run["head_repository"]["full_name"] == self.repository
        )

    def register_single_job_runner(self, name, label):
        return self.request(
            "actions/runners/generate-jitconfig",
            "POST",
            {
                "name": name,
                "runner_group_id": RUNNER_GROUP_OF_PERSONAL_REPOSITORIES,
                "labels": [label],
            },
        )

    def registered_runner(self, runner_id):
        runners = self.request("actions/runners?per_page=100")["runners"]
        return next((runner for runner in runners if runner["id"] == runner_id), None)

    def is_busy(self, runner_id):
        runner = self.registered_runner(runner_id)
        return runner is not None and runner["busy"]

    def remove_runner(self, runner_id):
        if self.registered_runner(runner_id) is not None:
            self.request(f"actions/runners/{runner_id}", "DELETE")
