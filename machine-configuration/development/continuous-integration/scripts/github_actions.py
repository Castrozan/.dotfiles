import json
import subprocess

RUNNER_GROUP_OF_PERSONAL_REPOSITORIES = 1
REQUEST_TIMEOUT_SECONDS = 60
NO_MACHINE_CAME = "was not acquired by Runner"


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

    def run(self, run_id):
        return self.request(f"actions/runs/{run_id}")

    def jobs(self, run_id):
        return self.request(f"actions/runs/{run_id}/jobs?per_page=100")["jobs"]

    def newest_push_to_main(self, workflow_id):
        newest = "branch=main&event=push&per_page=1"
        runs = self.request(f"actions/workflows/{workflow_id}/runs?{newest}")
        return runs["workflow_runs"][0]

    def newest_pushes_to_main(self):
        pushes = "branch=main&event=push&per_page=50"
        newest = {}
        for run in self.request(f"actions/runs?{pushes}")["workflow_runs"]:
            newest.setdefault(run["workflow_id"], run)
        return list(newest.values())

    def never_got_a_machine(self, job):
        annotations = self.request(f"check-runs/{job['id']}/annotations")
        return any(NO_MACHINE_CAME in note["message"] for note in annotations)

    def retry_failed_jobs(self, run_id):
        self.request(f"actions/runs/{run_id}/rerun-failed-jobs", "POST")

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

    def registered_runners(self):
        return self.request("actions/runners?per_page=100")["runners"]

    def remove_runner(self, runner_id):
        if any(runner["id"] == runner_id for runner in self.registered_runners()):
            self.request(f"actions/runners/{runner_id}", "DELETE")
