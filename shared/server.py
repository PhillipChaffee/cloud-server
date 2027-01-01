"""Operate one reviewed Terraform root with state in the Mac's Proton Drive."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
INPUT_STEMS = {"obsidian": "vault"}
BRAIN_ACTIONS = ("status", "init", "new-run", "plan", "apply", "reconcile", "resume", "destroy")
VERSION = "1.16.2"


class Refused(Exception):
    pass


class State(NamedTuple):
    lineage: str
    serial: int
    digest: str


def require(condition, message):
    if not condition:
        raise Refused(message)


def private_file(path, *, optional=False):
    if not os.path.lexists(path) and optional:
        return False
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1,
            f"Expected an owner-controlled regular file for {path.name}.")
    return True


def digest(path):
    private_file(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def project_token():
    token = os.environ.get("HCLOUD_TOKEN")
    require(token, "Supply the project-scoped HCLOUD_TOKEN in the environment.")
    return token


def safe_directory(path):
    require(path.resolve() == path and not path.is_relative_to(ROOT),
            "Private paths must be canonical and outside the checkout.")
    require(not any(os.path.lexists(parent / ".git") for parent in (path, *path.parents)),
            "Private paths cannot be in a Git worktree.")


def directory(path, *, create=False, parents=False):
    safe_directory(path)
    if create:
        path.mkdir(mode=0o700, parents=parents, exist_ok=True)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Use owner-only deployment directories (0700).")


def proton_root(home):
    root = Path(os.environ.get("PROTON_DRIVE_ROOT", ""))
    storage = home / "Library/CloudStorage"
    require(root.is_absolute() and root.is_relative_to(storage) and root != storage,
            "Set PROTON_DRIVE_ROOT to the absolute, signed-in Proton Drive folder under ~/Library/CloudStorage.")
    provider = root.relative_to(storage).parts[0]
    require(re.fullmatch(r"Proton ?Drive(?:-[^/()]+)?", provider, re.ASCII)
            and root.is_dir() and root.stat().st_uid == os.getuid(),
            "Select an existing Proton Drive folder in Finder. Do not use an old signed-out folder.")
    safe_directory(root)
    return root


@contextlib.contextmanager
def exclusive(directory):
    # Serialize CLI operations around review and Terraform's own state lock.
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


class Deployment:
    def __init__(self, name):
        self.name = name
        self.infra = ROOT / name / "infra"
        self.checker = ROOT / name / "tools/release.py"
        require(self.infra.resolve() == self.infra and self.infra.is_dir() and
                self.checker.resolve() == self.checker and self.checker.is_file(),
                "Missing service root or release checker.")
        home = Path.home().resolve(strict=True)
        self.remote = proton_root(home) / "cloud-server" / name
        self.state = self.remote / "terraform.tfstate"
        self.local = home / ".local/state/cloud-server" / name
        self.data = self.local / "terraform-data"
        self.runs = self.local / "runs"
        self.pending = self.local / "apply-pending"
        self.managed = self.local / "state-required"
        self.cache = self.data / "terraform.tfstate"
        self.backend = {"path": str(self.state), "workspace_dir": str(self.data / "workspaces")}
        self.env = dict(HOME=str(home), PATH=os.environ["PATH"], TF_DATA_DIR=str(self.data),
                        CHECKPOINT_DISABLE="1", TF_IN_AUTOMATION="1")
        require(not any(self.infra.glob("*.tfstate*")),
                "Found state in the checkout. Preserve it privately and reconcile before continuing.")
        safe_directory(self.local)
        safe_directory(self.remote)

    def state_snapshot(self, *, after_apply=False):
        if self.remote.is_dir():
            allowed = {"terraform.tfstate", "terraform.tfstate.backup"}
            require(all(p.name in allowed for p in self.remote.iterdir() if "tfstate" in p.name.lower()),
                    "Unexpected state copy or lock. Check for another writer or a Drive conflict.")
        backup = private_file(self.remote / "terraform.tfstate.backup", optional=True)
        if not private_file(self.state, optional=True):
            releases = self.remote / "releases"
            require(not (backup or os.path.lexists(self.managed) or
                         (releases.exists() and any(releases.iterdir()))),
                    "Expected state is missing. Check Proton Drive and reconcile before continuing.")
            return None

        raw = self.state.read_bytes()
        try:
            state = json.loads(raw)
        except ValueError as exc:
            raise Refused("Unreadable state. Check Proton Drive and reconcile.") from exc
        require(isinstance(state, dict) and state.get("version") == 4 and state.get("lineage")
                and type(state.get("serial")) is int and state.get("resources"),
                "Unexpected or empty state. Stop and reconcile.")
        snapshot = State(state["lineage"], state["serial"], hashlib.sha256(raw).hexdigest())
        if private_file(self.managed, optional=True) and not after_apply:
            require(self.managed.read_text() == snapshot.digest,
                    "State changed outside this tool. Check Drive history and reconcile.")
        return snapshot

    def workspace(self):
        workspaces = self.data / "workspaces"
        if os.path.lexists(workspaces):
            directory(workspaces)
            require(not any(workspaces.iterdir()), "Unexpected non-default workspace data.")
        marker = self.data / "environment"
        if private_file(marker, optional=True):
            require(marker.read_text().strip() == "default", "Only the default Terraform workspace is allowed.")

    def backend_matches(self):
        private_file(self.cache)
        backend = json.loads(self.cache.read_bytes())["backend"]
        require(backend["type"] == "local" and backend["config"] == self.backend,
                "Backend mismatch. Check the original Drive path before reinitializing.")

    def status(self):
        print(f"{self.name} | local status only | Proton sync unverified")
        for path in (self.local, self.data, self.remote.parent, self.remote, self.remote / "releases"):
            if os.path.lexists(path):
                directory(path)
        require(not os.path.lexists(self.pending), "Apply interrupted or unconfirmed. Reconcile before retrying.")
        state = self.state_snapshot()
        print(f"State present. Serial {state.serial}." if state else "No state found.")
        self.workspace()
        if os.path.lexists(self.cache):
            self.backend_matches()
            print("Local backend points to the selected Proton Drive folder.")
        else:
            print("Backend has not been initialized.")

    def terraform(self, *args, provider=False, **kwargs):
        env = self.env.copy()
        if provider:
            env["HCLOUD_TOKEN"] = project_token()
        return subprocess.run(["terraform", f"-chdir={self.infra}", *args], cwd=self.local,
                              env=env, stdin=subprocess.DEVNULL, check=True, **kwargs)

    def verify(self):
        self.workspace()
        self.backend_matches()
        result = self.terraform("workspace", "show", capture_output=True)
        require(result.stdout.strip() == b"default", "Expected the default workspace.")

    def init(self):
        self.terraform("init", "-input=false", "-lockfile=readonly", "-reconfigure",
                       *(f"-backend-config={key}={value}" for key, value in self.backend.items()))
        self.verify()
        state = self.state_snapshot()
        if state and not private_file(self.managed, optional=True):
            with self.managed.open("x") as file:
                file.write(state.digest)
        print(f"{self.name} initialized. Confirm Proton Drive sync separately.")

    def run_path(self):
        path = Path(os.environ.get("RUN", ""))
        require(path.is_absolute() and path.parent == self.runs, "Select a private RUN from ./server new-run.")
        directory(path)
        return path

    def check(self, run, mode):
        subprocess.run([sys.executable, "-IB", self.checker, "check", run, mode],
                       stdin=subprocess.DEVNULL, env=self.env, cwd=self.local, check=True)

    def validate_mode(self, mode):
        require(mode in ("create", "refresh", "steady"), "Unknown release mode.")
        require(bool(self.state_snapshot()) == (mode != "create"),
                "Creation needs a new deployment. Steady and refresh need existing state.")

    def operate(self, args):
        if args.command == "status":
            self.status()
            return
        require(not os.environ.get("CI") and not os.environ.get("GITHUB_ACTIONS"),
                "Use a private operator session outside CI.")
        require(not os.environ.get("TF_WORKSPACE"), "Unset TF_WORKSPACE.")
        require(not any(os.environ.get(k) for k in ("HCLOUD_ENDPOINT", "HETZNER_ENDPOINT")),
                "Unset cloud endpoint overrides.")
        initializing = args.command == "init"
        directory(self.local, create=initializing, parents=True)
        with exclusive(self.local):
            require(not os.path.lexists(self.pending), "Apply interrupted or unconfirmed. Reconcile before retrying.")
            directory(self.data, create=initializing)
            if not initializing or os.path.lexists(self.cache):
                self.backend_matches()
            for path in (self.runs, self.remote.parent, self.remote, self.remote / "releases"):
                directory(path, create=initializing)
            self.workspace()
            state = self.state_snapshot()
            require(initializing or not state or private_file(self.managed, optional=True),
                    "State appeared since initialization. Check its origin before reinitializing.")
            if args.command == "new-run":
                print(tempfile.mkdtemp(dir=self.runs, prefix="run-"))
                return
            version = json.loads(self.terraform("version", "-json", capture_output=True).stdout)
            require(version["terraform_version"] == VERSION, f"Use Terraform {VERSION}.")
            if initializing:
                self.init()
                return
            self.verify()
            run = self.run_path()
            if args.command == "plan":
                self.plan(run, args.mode)
            else:
                self.apply(run)

    def evidence(self, run, mode, *, inputs_only=False):
        # A saved plan embeds its own backend. Bind its exact bytes to the
        # destination we checked when generating it, including across checkouts.
        files = [run / name for name in ("manifest.json", "inventory.json", f"{INPUT_STEMS[self.name]}.tfvars.json")]
        if not inputs_only:
            files.extend([run / "plan.json", run / self.plan_name(mode)])
        hashes = {path.name: digest(path) for path in files}
        state = self.state_snapshot()
        if state:
            hashes[self.state.name] = state.digest
        account = hashlib.sha256(f"cloud-server/{self.name}/{project_token()}".encode()).hexdigest()
        return dict(mode=mode, service=self.name, path=str(self.state), hashes=hashes, account=account)

    def plan_name(self, mode):
        return "steady.plan" if mode == "steady" else f"{INPUT_STEMS[self.name]}.plan"

    def plan(self, run, mode):
        self.validate_mode(mode)
        stem = INPUT_STEMS[self.name]
        variables = run / f"{stem}.tfvars.json"
        allowed = {variables, run / "manifest.json", run / "inventory.json"}
        require(set(run.iterdir()) == allowed, "Use a fresh run containing exactly the three reviewed input files.")
        inputs = self.evidence(run, mode, inputs_only=True)
        steady = mode == "steady"
        plan = run / self.plan_name(mode)
        flags = ["-detailed-exitcode"] if steady else []
        try:
            self.terraform("plan", "-input=false", f"-var-file={variables}", f"-out={plan}", *flags,
                           provider=True, stdout=subprocess.DEVNULL)
        except subprocess.CalledProcessError as exc:
            if steady and exc.returncode == 2:
                private_file(plan)
                self.terraform("show", str(plan))
                raise Refused("Unexpected changes in steady.plan. Reconcile before continuing.") from exc
            raise
        binary = digest(plan)
        with (run / "plan.json").open("xb") as file:
            self.terraform("show", "-json", str(plan), stdout=file)
        expected = self.evidence(run, mode)
        require(binary == expected["hashes"][plan.name] and inputs == self.evidence(run, mode, inputs_only=True),
                "Plan or inputs changed while planning. Stop and reconcile.")
        self.check(run, mode)
        self.verify()
        self.validate_mode(mode)
        self.terraform("show", str(plan))
        require(self.evidence(run, mode) == expected, "Plan or inputs changed during review.")
        if steady:
            print("Verified. No changes.")
            return
        with (run / "review.json").open("x") as file:
            json.dump(expected, file)
        print("Review this saved plan and confirm the project before applying.")

    def apply(self, run):
        receipt = run / "review.json"
        private_file(receipt)
        expected = json.loads(receipt.read_bytes())
        mode = expected["mode"]
        require(mode in ("create", "refresh"), "Expected an approved change plan.")
        require(not os.path.lexists(run / "started"), "This plan has already been attempted.")
        self.validate_mode(mode)
        require(self.evidence(run, mode) == expected, "Plan, state, credentials or evidence changed. Stop and reconcile.")
        self.check(run, mode)
        plan = run / f"{INPUT_STEMS[self.name]}.plan"
        self.terraform("show", str(plan))
        approval = f"apply {self.name} {mode}"
        require(sys.stdin.isatty() and input(f"Confirm the reviewed plan by typing '{approval}': ") == approval,
                "Interactive approval required. No changes made.")
        self.verify()
        self.check(run, mode)
        require(self.evidence(run, mode) == expected, "Plan, state or evidence changed during review.")
        previous = self.state_snapshot()
        (run / "started").touch(exist_ok=False)
        with self.pending.open("x") as file:
            file.write(run.name)
        self.terraform("apply", "-input=false", str(plan), provider=True)
        current = self.state_snapshot(after_apply=True)
        require(current, "Missing state after apply. Stop and reconcile.")
        if previous:
            require(current.lineage == previous.lineage and current.serial > previous.serial,
                    "Unexpected state after refresh. Reconcile before continuing.")
        self.pending.write_text(current.digest)
        self.pending.replace(self.managed)
        print("Apply returned success. Check Proton Drive sync and verify a fresh steady plan.")


def dispatch():
    parser = argparse.ArgumentParser(prog="./server", description=__doc__, allow_abbrev=False,
                                     epilog="Brain: ./server ACTION brain [options]. Actions include "
                                     + ", ".join(BRAIN_ACTIONS) + ". See brain/README.md.")
    if len(sys.argv) >= 3 and sys.argv[2] == "brain":
        if sys.argv[1] not in BRAIN_ACTIONS:
            parser.error("unknown brain command")
        sys.modules["server"] = sys.modules[__name__]
        sys.path.insert(0, str(ROOT / "brain/tools"))
        import driver
        return driver.operate(sys.argv[1], sys.argv[3:])

    commands = parser.add_subparsers(dest="command", required=True)
    for action, help_text in [
        ("init", "initialize the local backend in the selected Proton Drive"),
        ("new-run", "print a new private run directory for RUN"),
        ("plan", "generate and verify a saved plan in RUN"),
        ("apply", "review and interactively apply the exact checked plan in RUN"),
        ("status", "check local paths without contacting Hetzner"),
    ]:
        command = commands.add_parser(action, help=help_text, allow_abbrev=False)
        command.add_argument("service", choices=INPUT_STEMS)
        if action == "plan":
            command.add_argument("--mode", choices=("create", "steady", "refresh"), default="steady")
    args = parser.parse_args()
    Deployment(args.service).operate(args)


def main():
    if sys.version_info < (3, 11):
        sys.exit("Use Python 3.11 or later.")
    os.umask(0o077)
    try:
        dispatch()
    except Refused as exc:
        sys.exit(str(exc))
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Command failed ({exc.returncode}). Preserve the run and reconcile before retrying.")
    except BlockingIOError:
        sys.exit("Another operation holds the local deployment lock.")
    except (OSError, KeyError, ValueError, TypeError, EOFError, KeyboardInterrupt, RuntimeError, subprocess.TimeoutExpired):
        sys.exit("Operation stopped. Check initialization, private paths and run files before continuing.")


if __name__ == "__main__":
    main()
