"""Drive ./server in an empty home with no access to the cloud or the user's tools."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]

TERRAFORM = """
import json, os, sys
from pathlib import Path

module, command, *flags = sys.argv[1:]
data = Path(os.environ["TF_DATA_DIR"])
assert module == f"-chdir={data.parent / 'terraform'}"
assert data.name == "tf-data" and Path.home() == data.parent
assert not {"HCLOUD_TOKEN", "TS_AUTHKEY", "TOGETHER_API_KEY", "BRAIN_GATEWAY_TOKEN", "TF_LOG", "TF_CLI_ARGS"} & os.environ.keys()
if command == "version":
    print(json.dumps(dict(terraform_version="old" if Path("old").exists() else "1.16.2")))
elif command == "init":
    assert "-lockfile=readonly" in flags and "-reconfigure" in flags
    config = dict(f.split("=", 2)[1:] for f in flags if f.startswith("-backend-config="))
    (data / "terraform.tfstate").write_text(json.dumps(dict(backend=dict(type="local", config=config))))
elif command == "workspace":
    assert flags == ["show"]
    print("other" if Path("other").exists() else "default")
else:
    raise AssertionError(command)
"""

RUNTIME = """
from pathlib import Path
PIN = "a" * 40

def verified(local):
    return Path.home()

def prepare(local, checkout):
    return verified(local)
"""

NETBOOT = """
from hashlib import sha256
import json, os, sys
from pathlib import Path

def cli():
    _, action, directory, *flags = sys.argv
    run = Path(directory)
    state = Path(os.environ["CLOUD_SERVER_BRAIN_STATE"])
    backend = json.loads((run / "tf-data/terraform.tfstate").read_text())["backend"]["config"]
    assert backend == dict(path=str(state), workspace_dir=str(run / "tf-data/workspaces"))
    service = run.parents[1].relative_to(Path.home() / ".local/state")
    assert state == Path(os.environ["PROTON_DRIVE_ROOT"]) / service / "terraform.tfstate"
    assert MODULE.name == "infra" and run == Path(os.environ["RUN"])
    with (Path.home() / "calls").open("a") as calls:
        print(action, *flags, file=calls)
    journal, plan = run / "ledger.json", run / "review.tfplan"
    if not journal.exists():
        assert action == "plan" and flags[0] == "--through-server"
        (run / "inputs.json").write_bytes(b"{}")
        ledger = dict(runtime_rev="a" * 40, setup_server=True, method="terraform-netboot",
                      run_id="one", gateway_ip="100.90.80.70", project_binding="fixture", identity_file="owner", recipient="owner",
                      inputs_sha256=sha256(b"{}").hexdigest(), stage="planned")
        state.touch()
    else:
        assert "--through-server" not in flags
        ledger = json.loads(journal.read_text())
    if action == "plan" or (action == "destroy" and not flags):
        plan.write_bytes(action.encode())
        ledger["review"] = dict(plan_sha256=sha256(plan.read_bytes()).hexdigest())
    elif action in ("apply", "destroy"):
        assert flags == ["--approve", "code"]
        ledger.pop("review")
        ledger["write_pending"] = action
        journal.write_text(json.dumps(ledger))
        state.write_text(json.dumps(dict(version=4, lineage="one", serial=1 if action == "apply" else 2,
                                         resources=[{}] if action == "apply" else [])))
        if (Path.home() / "interrupt").exists():
            raise SystemExit("interrupted")
        ledger.update(stage="setup-verified" if action == "apply" else "destroyed", write_pending=None)
    elif action == "status" and not (Path.home() / "interrupt").exists():
        ledger.update(stage="created", write_pending=None)
    journal.write_text(json.dumps(ledger))
"""


class Driver(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.drive = self.home / "Library/CloudStorage/ProtonDrive-test/My files"
        self.state = self.drive / "cloud-server/brain/terraform.tfstate"
        self.local = self.home / ".local/state/cloud-server/brain"
        self.calls = self.home / "calls"
        self.repo = self.home / "repo"
        tools = self.home / "scripts"
        for directory in (self.drive, tools, self.repo / "shared", self.repo / "brain/tools", self.repo / "brain/infra"):
            directory.mkdir(parents=True)
        for file in ("server", "shared/server.py", "brain/tools/driver.py"):
            shutil.copy(ROOT / file, self.repo / file)
        for file in ("main.tf", "outputs.tf", ".terraform.lock.hcl"):
            (self.repo / "brain/infra" / file).touch()
        (self.repo / "brain/tools/runtime.py").write_text(RUNTIME)
        (tools / "netboot.py").write_text(NETBOOT)
        (tools / "python3").symlink_to(sys.executable)
        (tools / "dirname").symlink_to(shutil.which("dirname"))
        (tools / "terraform").write_text(f"#!{sys.executable} -I\n" + TERRAFORM)
        (tools / "terraform").chmod(0o700)
        self.env = dict(HOME=str(self.home), PROTON_DRIVE_ROOT=str(self.drive), PATH=str(tools),
                        HCLOUD_TOKEN="fixture", TS_AUTHKEY="unused", TOGETHER_API_KEY="unused",
                        TF_LOG="TRACE", TF_CLI_ARGS="-destroy", CLOUD_SERVER_BRAIN_STATE="wrong")

    def cli(self, action, *flags, fails=False, **env):
        result = subprocess.run([self.repo / "server", action, "brain", *flags], text=True,
                                capture_output=True, env=self.env | env, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode != 0, fails, result.stdout + result.stderr)
        return (result.stderr if fails else result.stdout).strip()

    def plan(self):
        self.cli("init")
        self.env["RUN"] = self.cli("new-run")
        self.run_dir = Path(self.env["RUN"])
        self.cli("plan", "--project", "test")

    def test_one_run_through_destroy(self):
        self.plan()
        self.assertEqual(self.cli("new-run"), str(self.run_dir))
        self.assertEqual(self.calls.read_text(), "plan --through-server --project test\n")
        self.cli("apply", "--approve", "code")
        self.assertIn("setup-verified", self.cli("status", HCLOUD_TOKEN=""))
        self.cli("resume", "--step", "verify-server")
        self.cli("plan")
        self.cli("destroy")
        self.cli("destroy", "--approve", "code")
        self.assertIn("destroyed", self.cli("status"))
        self.assertEqual(self.calls.read_text().splitlines()[1:], [
            "apply --approve code", "resume --step verify-server", "plan", "destroy", "destroy --approve code"])
        self.assertEqual(list(self.state.parent.iterdir()), [self.state])
        self.assertFalse(list(self.repo.rglob("*.tfstate*")))

    def test_status_without_runtime_or_terraform(self):
        self.assertIn("Not initialized", self.cli("status"))
        self.assertFalse(self.local.exists())
        self.plan()
        (self.home / "scripts/terraform").unlink()
        (self.home / "scripts/netboot.py").unlink()
        self.assertIn("planned", self.cli("status", HCLOUD_TOKEN=""))
        self.assertEqual(self.calls.read_text().count("\n"), 1)

    def test_trial_isolation_and_invalid_selectors(self):
        for trial in ("", "trial-123", "trial-1234ABC45678", "trial-1234567890ab/../../brain"):
            self.cli("init", BRAIN_TRIAL=trial, fails=True)
        self.env["BRAIN_TRIAL"] = trial = "trial-1234567890ab"
        self.plan()
        self.cli("apply", "--approve", "code")
        self.assertFalse(self.local.exists())
        self.assertFalse(self.state.parent.exists())
        self.assertEqual(self.run_dir.parent, self.local.parent / "brain-trials" / trial / "runs")
        self.assertTrue((self.state.parent.parent / "brain-trials" / trial / self.state.name).is_file())
        del self.env["BRAIN_TRIAL"]
        self.assertIn("Not initialized", self.cli("status"))

    def test_refuse_linked_trial_parent(self):
        self.env["BRAIN_TRIAL"] = "trial-1234567890ab"
        for root in (self.local.parent, self.state.parent.parent):
            root.mkdir(mode=0o700, parents=True)
            link = root / "brain-trials"
            link.symlink_to(self.home)
            self.cli("init", fails=True)
            self.assertFalse((self.home / self.env["BRAIN_TRIAL"]).exists())
            link.unlink()

    def test_explicit_reconciliation_after_interrupted_apply(self):
        self.plan()
        interrupted = self.home / "interrupt"
        interrupted.touch()
        self.assertIn("interrupted", self.cli("apply", "--approve", "code", fails=True))
        for action in ("init", "status", "plan", "apply", "resume", "destroy"):
            self.assertIn("reconcile", self.cli(action, fails=True))
        self.cli("reconcile", fails=True)
        self.cli("plan", fails=True)
        interrupted.unlink()
        self.cli("reconcile")
        self.cli("apply", "--approve", "code", fails=True)
        self.cli("resume", "--step", "inspect-console")
        self.assertEqual(self.calls.read_text().splitlines()[1:], [
            "apply --approve code", "status", "status", "resume --step inspect-console"])

    def test_refuse_rebound_run_changed_evidence_and_linked_files(self):
        self.plan()
        other = self.run_dir.parent / "run-other"
        other.mkdir(mode=0o700)
        self.cli("plan", RUN=str(other), fails=True)
        for flag in ("--through-server", "@args", "--"):
            self.cli("plan", flag, fails=True)
        for file in ("inputs.json", "review.tfplan", "ledger.json"):
            path = self.run_dir / file
            saved = path.read_bytes()
            path.write_bytes(saved + b" ")
            self.cli("apply", "--approve", "code", fails=True)
            path.write_bytes(saved)
        self.state.unlink()
        self.state.symlink_to(self.run_dir / "ledger.json")
        self.cli("reconcile", fails=True)
        self.assertEqual(self.calls.read_text().count("\n"), 1)

    def test_refuse_stale_state_after_apply(self):
        self.plan()
        self.cli("apply", "--approve", "code")
        original = self.state.read_bytes()
        self.state.write_bytes(original + b" ")
        self.cli("plan", fails=True)
        self.state.write_bytes(original.replace(b"one", b"two"))
        self.cli("reconcile", fails=True)
        self.state.unlink()
        self.cli("init", fails=True)
        self.assertEqual(self.calls.read_text().count("\n"), 2)

    def test_reconciliation_cannot_move_the_deployment(self):
        self.plan()
        other = self.drive.parent / "other"
        other.mkdir()
        for action in ("init", "reconcile"):
            self.cli(action, PROTON_DRIVE_ROOT=str(other), fails=True)
        self.assertFalse((other / "cloud-server").exists())
        path = self.run_dir / "ledger.json"
        original = json.loads(path.read_text())
        for field in ("run_id", "project_binding", "identity_file", "recipient", "runtime_rev", "setup_server"):
            path.write_text(json.dumps(original | {field: "other"}))
            self.cli("reconcile", fails=True)
        self.assertEqual(self.calls.read_text().count("\n"), 1)

    def test_refuse_overrides_concurrent_writer_and_backend_drift(self):
        self.plan()
        for key in ("CI", "TF_WORKSPACE", "HCLOUD_ENDPOINT", "GITHUB_ACTIONS"):
            self.cli("plan", fails=True, **{key: "override"})
        fd = os.open(self.local, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn("lock", self.cli("plan", fails=True))
        finally:
            os.close(fd)
        for path in (self.run_dir / "other", self.run_dir / "old", self.state.parent / "conflict.tfstate",
                     self.run_dir / "terraform/terraform.tfstate", self.run_dir / "tf-data/environment"):
            path.write_text("wrong")
            self.cli("plan", fails=True)
            path.unlink()
        cache = self.run_dir / "tf-data/terraform.tfstate"
        cache.write_text(cache.read_text().replace(str(self.state), "/elsewhere"))
        for command in ("init", "status", "plan", "apply", "resume", "destroy", "reconcile"):
            self.assertIn("Backend mismatch", self.cli(command, fails=True))
        self.assertEqual(self.calls.read_text().count("\n"), 1)
