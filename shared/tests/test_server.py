"""Run the real CLI against private fixtures. Never contact a cloud account."""
import fcntl
import json
import os
from pathlib import Path
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import ExitStack

from obsidian.tests.test_release import archive, fixture

ROOT = Path(__file__).resolve().parents[2]
TERRAFORM = shutil.which("terraform")


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.checkout = self.base / "public checkout"
        self.home = self.base / "home"
        self.drive = self.home / "Library/CloudStorage/ProtonDrive-fixture/My files"
        self.drive.mkdir(parents=True)
        self.state = self.drive / "cloud-server/obsidian/terraform.tfstate"
        self.private = self.home / ".local/state/cloud-server/obsidian"
        self.data = self.private / "terraform-data"
        self.infra = self.checkout / "obsidian/infra"
        self.infra.mkdir(parents=True)
        (self.checkout / ".git").mkdir()
        self.entry = self.checkout / "server"
        shutil.copy(ROOT / "server", self.entry)
        shutil.copytree(ROOT / "shared", self.checkout / "shared", ignore=shutil.ignore_patterns("tests", "ci"))
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.home), PROTON_DRIVE_ROOT=str(self.drive))
        self.infra.joinpath("versions.tf").write_text(
            'terraform {\n  required_version = "= 1.16.2"\n  backend "local" {}\n}\n'
            'output "example" { value = "offline" }\n')
        (self.checkout / "obsidian/tools").mkdir()
        self.checker = self.checkout / "obsidian/tools/release.py"
        self.checker.write_text("import sys\nsys.exit(1)\n")

    def cli(self, *args, ok=True, approve=None):
        with ExitStack() as stack:
            stdin = subprocess.DEVNULL
            if approve is not None:
                master, stdin = pty.openpty()
                stack.callback(os.close, master)
                stack.callback(os.close, stdin)
                os.write(master, (approve + "\n").encode())
            result = subprocess.run([self.entry, *args], cwd=self.base, env=self.env, stdin=stdin,
                                    text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode == 0, ok, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("operator-fixture", result.stdout + result.stderr)
        return result.stdout + result.stderr


class Command(Sandbox):
    def test_status_and_bad_service_are_read_only(self):
        self.cli("status", "obsidian")
        for service in ("../obsidian", "shared", "unknown", "/tmp", "Obsidian"):
            self.cli("init", service, ok=False)
        self.assertFalse(self.private.exists())
        self.assertFalse(self.state.parent.exists())

    def test_never_create_drive_or_redirect_to_checkout(self):
        for root in ("", "relative", str(self.checkout), str(self.drive / "missing"), str(self.base)):
            self.env["PROTON_DRIVE_ROOT"] = root
            self.cli("init", "obsidian", ok=False)
        self.assertFalse(self.private.exists())
        self.assertFalse((self.drive / "missing").exists())

    def test_reject_symlink(self):
        (self.drive / "cloud-server").symlink_to(self.checkout)
        self.cli("init", "obsidian", ok=False)
        self.assertFalse((self.checkout / "obsidian/releases").exists())

    def test_invalid_targets_and_ambient_overrides(self):
        for key in ("CI", "GITHUB_ACTIONS", "TF_WORKSPACE", "HCLOUD_ENDPOINT", "HETZNER_ENDPOINT"):
            self.env[key] = "override"
            self.cli("init", "obsidian", ok=False)
            del self.env[key]
        for name in ("OtherProvider", "ProtonDrive-old (2026-12-29)"):
            stale = self.drive.parents[1] / name
            stale.mkdir()
            self.env["PROTON_DRIVE_ROOT"] = str(stale)
            self.cli("init", "obsidian", ok=False)
        self.env["PROTON_DRIVE_ROOT"] = str(self.drive)
        (self.drive / ".git").touch()
        self.cli("init", "obsidian", ok=False)
        self.assertFalse(self.private.exists())

    def test_misplaced_state(self):
        (self.infra / "errored.tfstate").touch()
        self.assertIn("checkout", self.cli("init", "obsidian", ok=False))
        self.assertFalse(self.private.exists())

    @unittest.skipUnless(TERRAFORM, "needs Terraform on PATH")
    def test_actual_terraform_lock_without_provider_or_apply(self):
        self.cli("init", "obsidian")
        state = json.dumps(dict(version=4, serial=1, lineage="12345678-aaaa-bbbb-cccc-123456789abc",
                                terraform_version="1.16.2", outputs={}, resources=[]))
        self.state.write_text(state)
        env = dict(self.env, TF_DATA_DIR=str(self.data), CHECKPOINT_DISABLE="1")

        def plan():
            return subprocess.run(
                [TERRAFORM, "plan", "-input=false", "-lock-timeout=0s", "-no-color", "-out=" + str(self.base / "test.plan")],
                text=True, capture_output=True, cwd=self.infra, env=env, timeout=15)

        with self.state.open("r+b") as stream:
            fcntl.lockf(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = plan()
            self.assertNotEqual(locked.returncode, 0)
            self.assertIn("Error acquiring the state lock", locked.stderr)
        released = plan()
        self.assertEqual(released.returncode, 0, released.stderr)
        self.assertEqual(self.state.read_text(), state)
        self.assertFalse(list(self.checkout.rglob("*.tfstate*")))

    @unittest.skipUnless(TERRAFORM, "needs Terraform on PATH")
    def test_actual_local_backend_with_spaces(self):
        self.cli("init", "obsidian")
        self.cli("init", "obsidian")
        backend = json.loads((self.data / "terraform.tfstate").read_text())["backend"]
        self.assertEqual(backend["type"], "local")
        self.assertEqual(backend["config"]["path"], str(self.state))
        self.assertEqual(backend["config"]["workspace_dir"], str(self.data / "workspaces"))
        self.assertFalse(self.state.exists())
        self.assertFalse(list(self.checkout.rglob("*.tfstate*")))
        self.assertFalse((self.infra / ".terraform").exists())
        self.assertTrue((self.state.parent / "releases").is_dir())
        run = Path(self.cli("new-run", "obsidian").strip())
        self.assertEqual(run.parent, self.private / "runs")
        self.assertEqual(run.stat().st_mode & 0o777, 0o700)
        self.assertNotEqual(self.cli("new-run", "obsidian").strip(), str(run))
        (self.data / "environment").write_text("wrong")
        self.cli("init", "obsidian", ok=False)


# This is the only Terraform on PATH in the command lifecycle tests. It reads
# the service's synthetic saved-plan fixtures. The real release checker runs.
STUB = r"""
import json, os, shutil, sys, zipfile
from pathlib import Path

args = sys.argv[1:]
assert not any(k.startswith(("TF_CLI_ARGS", "TF_LOG", "TF_VAR_")) for k in os.environ)
if args[0].startswith("-chdir="):
    args.pop(0)
command = args.pop(0)
home = Path.home()
data = Path(os.environ["TF_DATA_DIR"])
cache = data / "terraform.tfstate"
assert ("HCLOUD_TOKEN" in os.environ) == (command in ("plan", "apply"))
if command == "version":
    print(json.dumps({"terraform_version": "1.16.2"}))
elif command == "init":
    assert "-lockfile=readonly" in args and "-reconfigure" in args
    config = dict(item.split("=", 2)[1:] for item in args if item.startswith("-backend-config="))
    cache.write_text(json.dumps(dict(backend=dict(type="local", config=config))))
elif command == "workspace":
    assert args == ["show"]
    print("wrong" if (home / "wrong").exists() else "default")
elif command == "plan":
    out = Path(next(x[5:] for x in args if x.startswith("-out=")))
    assert ("-detailed-exitcode" in args) == (out.name == "steady.plan")
    assert "-var-file=" + str(out.parent / "vault.tfvars.json") in args
    shutil.copyfile(home / "fixture.plan", out)
    if (home / "drift").exists():
        sys.exit(2)
elif command == "show":
    if "-json" in args:
        with zipfile.ZipFile(args[-1]) as saved:
            sys.stdout.buffer.write(saved.read("tfplan"))
    else:
        print("synthetic review")
        if (home / "swap").exists():
            Path(args[-1]).write_bytes(b"swapped")
elif command == "apply":
    assert args == ["-input=false", args[-1]]
    path = Path(args[-1])
    assert path.name == "vault.plan" and path.read_bytes() == (home / "fixture.plan").read_bytes()
    with (home / "applied").open("a") as record:
        print(path.parent.name, file=record)
    state = Path(json.loads(cache.read_text())["backend"]["config"]["path"])
    if (home / "fail").exists():
        sys.exit(1)
    if (home / "unchanged").exists():
        sys.exit(0)
    serial = json.loads(state.read_text())["serial"] + 1 if state.exists() else 1
    lineage = "changed" if (home / "other").exists() else "initial"
    state.write_text(json.dumps(dict(version=4, serial=serial, lineage=lineage, resources=[{"mode": "managed"}])))
else:
    raise AssertionError(command)
"""


class Lifecycle(Sandbox):
    def setUp(self):
        super().setUp()
        tools = self.base / "tools"
        tools.mkdir()
        (tools / "python3").symlink_to(sys.executable)
        (tools / "dirname").symlink_to(shutil.which("dirname"))
        stub = tools / "terraform"
        stub.write_text(f"#!{sys.executable} -I\n" + STUB)
        stub.chmod(0o700)
        self.env.update(PATH=str(tools), HCLOUD_TOKEN="operator-fixture", TF_CLI_ARGS_plan="-destroy",
                        TF_VAR_test="bad", TF_LOG="TRACE", TF_DATA_DIR=str(self.checkout))
        shutil.copyfile(ROOT / "obsidian/tools/release.py", self.checker)
        for name in ("main.tf", "variables.tf", "versions.tf", "outputs.tf", ".terraform.lock.hcl",
                     "first-boot.yaml.tftpl"):
            shutil.copyfile(ROOT / "obsidian/infra" / name, self.infra / name)
        self.applied = self.home / "applied"
        self.cli("init", "obsidian")

    def inputs(self, mode="create"):
        run = Path(self.cli("new-run", "obsidian").strip())
        self.env["RUN"] = str(run)
        files = fixture(mode)
        with zipfile.ZipFile(self.home / "fixture.plan", "w") as target:
            for name, contents in archive(files.pop("plan")).items():
                target.writestr(name, contents)
        for name, values in files.items():
            (run / (name + ".json")).write_text(json.dumps(values))
        return run

    def planned(self, mode="create"):
        run = self.inputs(mode)
        self.assertIn("synthetic review", self.cli("plan", "obsidian", "--mode", mode))
        self.assertNotIn("operator-fixture", (run / "review.json").read_text())
        return run

    def existing(self):
        self.state.write_text(json.dumps(dict(version=4, serial=1, lineage="initial", resources=[{}])))
        self.cli("init", "obsidian")

    def test_create_steady_refresh(self):
        first = self.planned()
        self.cli("apply", "obsidian", ok=False)
        self.cli("apply", "obsidian", approve="apply obsidian refresh", ok=False)
        self.assertFalse(self.applied.exists())
        self.cli("apply", "obsidian", approve="apply obsidian create")
        self.assertIn("State present", self.cli("status", "obsidian"))
        self.cli("apply", "obsidian", approve="apply obsidian create", ok=False)
        steady = self.inputs("steady")
        self.assertIn("No changes", self.cli("plan", "obsidian"))
        self.assertTrue((steady / "steady.plan").is_file())
        self.assertFalse((steady / "review.json").exists())
        self.cli("apply", "obsidian", approve="apply obsidian steady", ok=False)
        refresh = self.planned("refresh")
        self.cli("apply", "obsidian", approve="apply obsidian refresh")
        self.assertEqual(self.applied.read_text().splitlines(), [first.name, refresh.name])
        self.assertEqual(json.loads(self.state.read_text())["serial"], 2)
        self.assertFalse(list(self.checkout.rglob("*.tfstate*")))
        self.assertEqual({p.name for p in self.state.parent.iterdir()}, {"terraform.tfstate", "releases"})
        self.state.unlink()
        self.assertIn("missing", self.cli("init", "obsidian", ok=False))

    def test_refuse_edited_evidence_and_changed_token(self):
        run = self.planned()
        for name in ("vault.plan", "plan.json", "vault.tfvars.json", "inventory.json", "manifest.json"):
            file = run / name
            saved = file.read_bytes()
            file.write_bytes(saved + b" ")
            self.assertIn("changed", self.cli("apply", "obsidian", approve="apply obsidian create", ok=False))
            file.write_bytes(saved)
        self.env["HCLOUD_TOKEN"] = "another-project"
        self.cli("apply", "obsidian", approve="apply obsidian create", ok=False)
        del self.env["HCLOUD_TOKEN"]
        self.cli("apply", "obsidian", approve="apply obsidian create", ok=False)
        self.assertFalse(self.applied.exists())
        self.assertFalse((self.private / "apply-pending").exists())

    def test_unexpected_change_during_review(self):
        run = self.inputs()
        (self.home / "swap").touch()
        self.cli("plan", "obsidian", "--mode", "create", ok=False)
        self.assertFalse((run / "review.json").exists())
        self.assertFalse(self.applied.exists())

    def test_gate_refuses_bad_inventory(self):
        run = self.inputs()
        (run / "inventory.json").write_text("{}")
        self.assertIn("release rejected", self.cli("plan", "obsidian", "--mode", "create", ok=False))
        self.assertFalse((run / "review.json").exists())

    def test_refuse_stale_or_unbound_backend(self):
        self.planned()
        other = self.drive.parent / "other"
        other.mkdir()
        self.env["PROTON_DRIVE_ROOT"] = str(other)
        self.assertIn("Backend mismatch", self.cli("init", "obsidian", ok=False))
        self.assertFalse((other / "cloud-server").exists())
        self.env["PROTON_DRIVE_ROOT"] = str(self.drive)
        cache = self.data / "terraform.tfstate"
        content = json.loads(cache.read_text())
        content["backend"]["config"]["path"] = str(self.infra / "terraform.tfstate")
        cache.write_text(json.dumps(content))
        for cmd in ("init", "apply", "status"):
            self.assertIn("Backend mismatch", self.cli(cmd, "obsidian", ok=False))
        self.assertFalse(self.applied.exists())

    def test_workspaces_and_concurrent_commands(self):
        self.inputs()
        fd = os.open(self.private, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn("lock", self.cli("new-run", "obsidian", ok=False))
        finally:
            os.close(fd)
        (self.home / "wrong").touch()
        self.assertIn("workspace", self.cli("plan", "obsidian", "--mode", "create", ok=False))
        (self.home / "wrong").unlink()
        (self.data / "workspaces").symlink_to(self.checkout)
        self.cli("init", "obsidian", ok=False)
        self.assertFalse(self.applied.exists())

    def test_require_fresh_private_run_and_inputs(self):
        run = self.inputs()
        self.cli("plan", "obsidian", ok=False)
        self.cli("plan", "obsidian", "--mode", "refresh", ok=False)
        run.chmod(0o755)
        self.cli("plan", "obsidian", "--mode", "create", ok=False)
        run.chmod(0o700)
        (run / "vault.plan").touch()
        self.cli("plan", "obsidian", "--mode", "create", ok=False)
        (run / "vault.plan").unlink()
        (run / "manifest.json").unlink()
        (run / "manifest.json").symlink_to(run / "inventory.json")
        self.cli("plan", "obsidian", "--mode", "create", ok=False)
        self.env["RUN"] = str(self.checkout)
        self.cli("plan", "obsidian", "--mode", "create", ok=False)
        self.assertFalse(self.applied.exists())

    def test_failed_apply_requires_reconciliation(self):
        self.planned()
        (self.home / "fail").touch()
        self.cli("apply", "obsidian", approve="apply obsidian create", ok=False)
        for command in ("init", "new-run", "plan", "apply", "status"):
            self.assertIn("Reconcile", self.cli(command, "obsidian", ok=False))
        self.assertEqual(len(self.applied.read_text().splitlines()), 1)

    def test_steady_drift_has_diagnostic_without_receipt(self):
        self.existing()
        run = self.inputs("steady")
        (self.home / "drift").touch()
        result = self.cli("plan", "obsidian", ok=False)
        self.assertIn("synthetic review", result)
        self.assertIn("Unexpected changes", result)
        self.assertFalse((run / "review.json").exists())

    def test_unexpected_state_or_lock(self):
        for name in ("terraform.tfstate.backup", "releases/record", ".terraform.tfstate.lock.info"):
            path = self.state.parent / name
            path.touch()
            self.cli("init", "obsidian", ok=False)
            path.unlink()
        self.state.symlink_to(self.data / "terraform.tfstate")
        self.cli("init", "obsidian", ok=False)
        self.state.unlink()
        self.state.write_text("{}")
        self.cli("init", "obsidian", ok=False)
        self.existing()
        conflict = self.state.with_name("terraform (conflicted copy).tfstate")
        conflict.write_bytes(self.state.read_bytes())
        self.assertIn("Drive conflict", self.cli("status", "obsidian", ok=False))
        conflict.unlink()
        self.planned("refresh")
        self.state.write_text(self.state.read_text() + " ")
        self.assertIn("changed outside", self.cli("apply", "obsidian", approve="apply obsidian refresh", ok=False))
        self.assertFalse(self.applied.exists())

    def bad_refresh(self, scenario):
        self.existing()
        self.planned("refresh")
        (self.home / scenario).touch()
        self.assertIn("Unexpected state", self.cli("apply", "obsidian", approve="apply obsidian refresh", ok=False))
        self.assertTrue((self.private / "apply-pending").is_file())

    def test_refresh_requires_new_serial(self):
        self.bad_refresh("unchanged")

    def test_refresh_requires_same_lineage(self):
        self.bad_refresh("other")
