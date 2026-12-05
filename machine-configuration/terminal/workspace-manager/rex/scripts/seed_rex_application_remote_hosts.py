import json
import plistlib
import subprocess
import sys
import uuid


REX_PREFERENCES_DOMAIN = "com.superlogical.rex"
SAVED_REMOTE_HOSTS_KEY = "RexSync.servers"
SAVED_REMOTE_HOSTS_FORMAT_VERSION = 1
REMOTE_HOST_IDENTIFIER_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "rex.remote-host")
COMMAND_TIMEOUT_SECONDS = 10


def run_defaults(arguments):
    return subprocess.run(
        ["/usr/bin/defaults", *arguments],
        capture_output=True,
        check=False,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )


def read_saved_remote_hosts():
    exported = run_defaults(["export", REX_PREFERENCES_DOMAIN, "-"])
    if exported.returncode != 0:
        return {"formatVersion": SAVED_REMOTE_HOSTS_FORMAT_VERSION, "records": []}
    stored = plistlib.loads(exported.stdout).get(SAVED_REMOTE_HOSTS_KEY)
    if not stored:
        return {"formatVersion": SAVED_REMOTE_HOSTS_FORMAT_VERSION, "records": []}
    return json.loads(stored)


def secure_shell_locator(machine):
    return f"ssh://{machine}"


def remote_host_record(machine):
    return {
        "acceptsAnonymousClients": False,
        "icon": "globe",
        "id": str(uuid.uuid5(REMOTE_HOST_IDENTIFIER_NAMESPACE, machine)).upper(),
        "locators": [secure_shell_locator(machine)],
        "name": machine,
    }


def is_already_saved(machine, records):
    return any(
        record.get("name", "").lower() == machine.lower()
        or secure_shell_locator(machine) in record.get("locators", [])
        for record in records
    )


def write_saved_remote_hosts(saved_remote_hosts):
    encoded = json.dumps(saved_remote_hosts, separators=(",", ":")).encode()
    written = run_defaults(
        [
            "write",
            REX_PREFERENCES_DOMAIN,
            SAVED_REMOTE_HOSTS_KEY,
            "-data",
            encoded.hex(),
        ]
    )
    if written.returncode != 0:
        sys.exit(written.stderr.decode().strip())


def seed_remote_hosts(machines):
    saved_remote_hosts = read_saved_remote_hosts()
    records = saved_remote_hosts.setdefault("records", [])
    missing_machines = [
        machine for machine in machines if not is_already_saved(machine, records)
    ]
    if not missing_machines:
        return
    records.extend(remote_host_record(machine) for machine in missing_machines)
    write_saved_remote_hosts(saved_remote_hosts)


if __name__ == "__main__":
    seed_remote_hosts(sys.argv[1:])
