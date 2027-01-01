"""Bind the pinned netboot lifecycle to one private run and one Proton state."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import runtime
from server import ROOT, VERSION, directory, digest, exclusive, private_file, proton_root, require, safe_directory


MODULE = ROOT / "brain/infra"
FILES = ("main.tf", "outputs.tf", ".terraform.lock.hcl")
RECONCILE = "Preserve RUN and use ./server reconcile brain before retrying."


def private(path, *, optional=False):
    if not private_file(path, optional=optional):
        return False
    require(not path.stat().st_mode & 0o077, f"Use an owner-only file for {path.name}.")
    return True


def snapshot(path):
    allowed = {path.name, path.name + ".backup"}
    require(all(p.name in allowed for p in path.parent.iterdir() if "tfstate" in p.name.lower()),
            "Unexpected state copy or lock. Check for a Drive conflict or another writer.")
    backup = private(path.with_suffix(".tfstate.backup"), optional=True)
    if not private(path, optional=True) or not path.stat().st_size:
        # Netboot creates a zero-length file to lock during the first inspection.
        require(not backup, "Missing state beside a backup. Check Proton Drive.")
        return None
    raw = path.read_bytes()
    state = json.loads(raw)
    require(isinstance(state, dict) and state.get("version") == 4 and isinstance(state.get("resources"), list)
            and isinstance(state.get("lineage"), str) and state["lineage"]
            and type(state.get("serial")) is int and state["serial"] >= 0, "Unexpected Terraform state.")
    return dict(lineage=state["lineage"], serial=state["serial"], sha256=hashlib.sha256(raw).hexdigest())


def check_progress(previous, current):
    if previous and previous != current:
        require(current and current["lineage"] == previous["lineage"] and current["serial"] > previous["serial"],
                "State missing, replaced or rolled back. Check Proton Drive history.")


def save(path, record):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as file:
        json.dump(record, file)
        file.flush()
        os.fsync(file.fileno())
    os.replace(file.name, path)


class Run:
    def __init__(self, local, state, initializing):
        self.state = state
        self.active = local / "active.json"
        runs = local / "runs"
        directory(runs, create=initializing)
        if private(self.active, optional=True):
            self.record = json.loads(self.active.read_bytes())
            require(self.record["state"] == str(state) and self.record["pin"] == runtime.PIN,
                    "Select the original Proton Drive path and runtime revision.")
        else:
            require(initializing and not any(runs.iterdir()) and not snapshot(state) and not state.exists(),
                    "An empty deployment requires ./server init brain. Restore any original run first.")
            run = tempfile.mkdtemp(dir=runs, prefix="run-")
            self.record = dict(run=run, state=str(state), pin=runtime.PIN, snapshot=None,
                               identity=None, ledger=None, review=None)
            save(self.active, self.record)
        self.path = Path(self.record["run"])
        require(self.path.parent == runs and self.path.name.startswith("run-"), "Unexpected active RUN.")
        directory(self.path)
        self.module = self.path / "terraform"
        self.data = self.path / "tf-data"
        self.cache = self.data / "terraform.tfstate"
        self.backend = dict(path=str(state), workspace_dir=str(self.data / "workspaces"))

    def terraform(self, *args):
        env = dict(HOME=str(self.path), PATH=os.environ["PATH"], TF_DATA_DIR=str(self.data),
                   TF_CLI_CONFIG_FILE=os.devnull, TF_IN_AUTOMATION="1", TF_INPUT="0", CHECKPOINT_DISABLE="1")
        return subprocess.run(["terraform", f"-chdir={self.module}", *args], env=env, cwd=self.path,
                              stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=600).stdout

    def backend_matches(self, *, initializing=False):
        workspaces = self.data / "workspaces"
        if os.path.lexists(workspaces):
            directory(workspaces)
            require(not any(workspaces.iterdir()), "Unexpected non-default workspace data.")
        marker = self.data / "environment"
        if private(marker, optional=True):
            require(marker.read_text().strip() == "default", "Only the default workspace is allowed.")
        if private(self.cache, optional=initializing):
            backend = json.loads(self.cache.read_bytes())["backend"]
            require(backend["type"] == "local" and backend["config"] == self.backend,
                    "Backend mismatch. Check the original Proton Drive path.")

    def prepare(self, action):
        initializing = action == "init"
        for folder in (self.module, self.data):
            directory(folder, create=initializing)
        require(MODULE.resolve() == MODULE and not any(MODULE.glob("*.tfstate*")) and not any(self.path.glob("*.tfstate*"))
                and all(p.name in FILES for p in self.module.iterdir()),
                "Unexpected Terraform files. Preserve any local state before continuing.")
        for name in FILES:
            source, target = MODULE / name, self.module / name
            private_file(source)
            if initializing and not os.path.lexists(target):
                shutil.copyfile(source, target)
            require(private(target) and digest(target) == digest(source), "The Terraform module changed.")
        self.backend_matches(initializing=initializing)
        if action == "status":
            return
        version = json.loads(self.terraform("version", "-json"))
        require(version["terraform_version"] == VERSION, f"Use Terraform {VERSION}.")
        if initializing:
            self.terraform("init", "-input=false", "-lockfile=readonly", "-reconfigure",
                           *(f"-backend-config={key}={value}" for key, value in self.backend.items()))
            self.backend_matches()
        require(self.terraform("workspace", "show").strip() == b"default", "Use the default workspace.")

    def ledger(self):
        path = self.path / "ledger.json"
        if not private(path, optional=True):
            require(self.record["identity"] is None, "Restore the original run ledger.")
            return {}, None
        ledger = json.loads(path.read_bytes())
        require(ledger["method"] == "terraform-netboot" and ledger["runtime_rev"] == runtime.PIN
                and ledger["setup_server"] is True, "Use the original through-server run.")
        keys = ("run_id", "project_binding", "inputs_sha256", "identity_file", "recipient", "gateway_ip")
        identity = {key: ledger[key] for key in keys}
        require(self.record["identity"] in (None, identity) and private(self.path / "inputs.json")
                and digest(self.path / "inputs.json") == ledger["inputs_sha256"], "Run identity or inputs changed.")
        return ledger, identity

    def invoke(self, checkout, action, flags, ledger, before):
        require(os.getenv("RUN") == str(self.path), "Set RUN to the private path printed by ./server new-run brain.")
        if action == "plan" and not ledger:
            flags = ["--through-server", *flags]
        else:
            require(ledger, "Begin with ./server plan brain.")
        plan = self.path / "review.tfplan"
        private(plan, optional=True)
        if action == "apply" or (action == "destroy" and any(f.split("=", 1)[0] == "--approve" for f in flags)):
            require(self.record["review"] and self.record["review"] == digest(plan),
                    "Plan or price changed. Review a new plan.")
        sys.path.insert(0, str(checkout / "scripts"))
        import netboot

        netboot.MODULE = MODULE
        os.environ["CLOUD_SERVER_BRAIN_STATE"] = str(self.state)
        os.environ.pop("BRAIN_RECOVERY_SERVER_ID", None)
        sys.argv = ["./server", "status" if action == "reconcile" else action, str(self.path), *flags]
        netboot.cli()
        self.backend_matches()
        after = snapshot(self.state)
        ledger, identity = self.ledger()
        require(ledger and (after or not ledger.get("live_ids")), "Missing state after operation. " + RECONCILE)
        check_progress(before, after)
        if action in ("plan", "resume") or ledger.get("review"):
            require(before == after, "Unexpected state change. " + RECONCILE)
        review = ledger.get("review") if action in ("plan", "destroy") else None
        if review:
            require(private(plan) and digest(plan) == review["plan_sha256"], "Review changed while planning.")
        self.record.update(identity=identity, ledger=digest(self.path / "ledger.json"), snapshot=after,
                           review=review["plan_sha256"] if review else None)
        save(self.active, self.record)
        require(not ledger.get("write_pending") or ledger["write_pending"] == "destroy",
                "An unresolved purchase still needs manual investigation. Do not retry it.")

    def check(self, action):
        current = snapshot(self.state)
        previous = self.record["snapshot"]
        check_progress(previous, current)
        ledger, _ = self.ledger()
        if action != "reconcile":
            require(current == previous, "State changed. " + RECONCILE)
            require(self.record["ledger"] == (digest(self.path / "ledger.json") if ledger else None),
                    "Ledger changed. " + RECONCILE)
            pending = ledger.get("write_pending")
            require(not pending or (pending == action == "destroy"), "Unresolved operation. " + RECONCILE)
        return ledger, current


def operate(action: str, flags: list[str]) -> None:
    require(not any(f.startswith("@") or f.split("=", 1)[0] in ("--", "--through-server") for f in flags),
            "Use the documented brain options. The first plan always includes server setup.")
    if action in ("init", "new-run", "status"):
        parser = argparse.ArgumentParser(prog=f"./server {action} brain", allow_abbrev=False)
        if action == "init":
            parser.add_argument("--checkout", type=Path, help="absolute path to the trusted upstream checkout")
        options = parser.parse_args(flags)
    if action != "status":
        require(not os.getenv("CI") and not os.getenv("GITHUB_ACTIONS"), "Use a private operator session outside CI.")
        require(not any(os.getenv(k) for k in ("TF_WORKSPACE", "HCLOUD_ENDPOINT", "HETZNER_ENDPOINT")),
                "Unset Terraform workspace and cloud endpoint overrides.")
    home = Path.home().resolve(strict=True)
    drive = proton_root(home)
    service = Path("cloud-server/brain")
    if "BRAIN_TRIAL" in os.environ:
        trial = os.environ["BRAIN_TRIAL"]
        require(re.fullmatch(r"trial-[a-f0-9]{12}", trial), "Invalid BRAIN_TRIAL. Use trial- and 12 lowercase hex digits.")
        service = Path("cloud-server/brain-trials") / trial
    local = home / ".local/state" / service
    remote = drive / service
    state = remote / "terraform.tfstate"
    safe_directory(local)
    safe_directory(remote)
    initializing = action == "init"
    if action == "status":
        print("brain | local status only | Proton sync unverified")
        if not os.path.lexists(local):
            require(not os.path.lexists(remote) or not any(remote.iterdir()), "Restore the original local run.")
            print("Not initialized.")
            return
    directory(local, create=initializing, parents=True)
    with exclusive(local):
        fresh = initializing and not os.path.lexists(local / "active.json")
        for component in service.parts:
            drive /= component
            directory(drive, create=fresh)
        run = Run(local, state, initializing)
        ledger, current = run.check(action)
        if initializing:
            require(not options.checkout or options.checkout.is_absolute(), "Use an absolute checkout path.")
            runtime.prepare(local, options.checkout)
        run.prepare(action)
        if initializing:
            print("Brain initialized. Confirm Proton Drive sync separately.")
        elif action == "status":
            print(f"Stage {ledger.get('stage', 'unplanned')}. Local backend verified.")
            print(f"State present. Serial {current['serial']}." if current else "No resources recorded.")
        elif action == "new-run":
            print(run.path)
        else:
            run.invoke(runtime.verified(local), action, flags, ledger, current)
