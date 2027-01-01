"""Apply the real module against a loopback Hetzner fixture and race a second saved apply."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "brain/tools"))
import runtime
from server import ROOT

IDS = {"hcloud_firewall.brain": 11, "hcloud_ssh_key.brain": 12, "hcloud_server.brain": 13}
SSH = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIO5+LPS4Xj7gM3NmdCnN8F6drsTBHnV+IMyKLc1f1nHq"
BASE = dict(name="brain-trial", labels={"brain-run": "trial"}, created="2025-01-01T00:00:00Z")
FIREWALL = dict(BASE, id=11, rules=[], applied_to=[])
SSH_KEY = dict(BASE, id=12, public_key=SSH, fingerprint="aa:bb:cc")
IMAGE = dict(id=55, type="system", status="available", name="debian-13", architecture="x86")
SHAPE = dict(id=4, name="cpx42", architecture="x86")
LOCATION = dict(id=3, name="hel1")
SERVER = dict(BASE, id=13, status="running", image=IMAGE, server_type=SHAPE, location=LOCATION,
              datacenter=dict(id=45, name="hel1-dc2", location=LOCATION), public_net=dict(
                  ipv4=dict(id=111, ip="192.0.2.1"), ipv6=dict(id=112, ip="2001:db8::/64"),
                  firewalls=[dict(id=11, status="applied")]))
RESPONSES = {
    ("GET", "/v1/server_types"): dict(server_types=[SHAPE]),
    ("GET", "/v1/images"): dict(images=[IMAGE]),
    ("GET", "/v1/firewalls/11"): dict(firewall=FIREWALL),
    ("GET", "/v1/ssh_keys/12"): dict(ssh_key=SSH_KEY),
    ("GET", "/v1/servers/13"): dict(server=SERVER),
    ("POST", "/v1/firewalls"): dict(firewall=FIREWALL, actions=[]),
    ("POST", "/v1/ssh_keys"): dict(ssh_key=SSH_KEY),
    ("POST", "/v1/servers"): dict(server=SERVER, action=dict(id=23, status="success")),
}


class Cloud(BaseHTTPRequestHandler):
    def respond(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        reply = RESPONSES.get((self.command, self.path.partition("?")[0]))
        if reply is None:
            self.send_error(404)
            return
        self.send_response(201 if self.command == "POST" else 200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    do_GET = do_POST = respond

    def log_message(self, *args):
        pass


def exercise(home, checkout, port, state):
    release = runtime.prepare(home, checkout)
    sys.path.insert(0, str(release / "scripts"))
    import netboot_session

    state.parent.mkdir(parents=True)
    os.environ["CLOUD_SERVER_BRAIN_STATE"] = str(state)
    workspace = home / "terraform"
    workspace.mkdir()
    for name in ("main.tf", "outputs.tf", ".terraform.lock.hcl"):
        shutil.copyfile(ROOT / "brain/infra" / name, workspace / name)
    inputs = dict(run_id="trial", server_type="cpx42", location="hel1", setup_server=True,
                  owner_ssh_public_key=SSH, user_data="#cloud-config\n{}\n")
    (workspace / "fixture.auto.tfvars.json").write_text(json.dumps(inputs))
    (home / "python3").symlink_to(sys.executable)
    env = dict(PATH=str(home), HOME=str(home), CHECKPOINT_DISABLE="1", TF_CLI_CONFIG_FILE=os.devnull,
               TF_DATA_DIR=str(home / "tf-data"))
    tf = [shutil.which("terraform"), f"-chdir={workspace}"]

    def run(*args, check=True):
        return subprocess.run([*tf, *args], env=env, check=check, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=90, umask=0o077)

    run("init", "-input=false", "-lockfile=readonly", f"-backend-config=path={state}",
        f"-backend-config=workspace_dir={home}/tf-data/workspaces")
    env.update(HCLOUD_TOKEN="0" * 64, HCLOUD_ENDPOINT=f"http://127.0.0.1:{port}/v1",
               HTTPS_PROXY="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1", NO_PROXY="127.0.0.1")
    run("plan", "-input=false", "-out=review.tfplan")
    completed = []

    def check_lock(ids, guard):
        assert ids == IDS
        guard()
        blocked = run("apply", "-input=false", "-lock-timeout=0s", "-no-color", "review.tfplan", check=False)
        assert blocked.returncode and b"Error acquiring the state lock" in blocked.stderr
        assert b"OperationTypeApply" in blocked.stderr and os.fsencode(state) in blocked.stderr
        guard()
        completed.append(ids)

    def record(output, code):
        if code is not None:
            assert code == 0 and b'"provision_complete"' in output, output

    netboot_session.apply([*tf, "apply", "-json", "review.tfplan"], env, home, "trial", record, check_lock)
    assert completed == [IDS] and not (workspace / "terraform.tfstate").exists()
    resources = json.loads(state.read_bytes())["resources"]
    setup, = [item for item in resources if item["type"] == "terraform_data"]
    assert setup["instances"][0]["attributes"]["output"]["value"] == {"ids": IDS, "run_id": "trial"}
    run("plan", "-input=false", "-detailed-exitcode")
    print("Verified lock contention during setup, saved IDs in Proton state and a clean follow-up plan.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="local upstream checkout containing the pinned revision")
    parser.add_argument("--drive", action="store_true", help="use a disposable folder in PROTON_DRIVE_ROOT")
    args = parser.parse_args()
    drive = None
    if args.drive:
        from server import proton_root
        drive = proton_root(Path.home().resolve())
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Cloud) as api:
        thread = threading.Thread(target=api.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory(dir=drive or tmp, prefix="brain-lock-test-") as folder:
                state = Path(folder).resolve() / "brain/terraform.tfstate"
                exercise(Path(tmp).resolve(), args.checkout.resolve() if args.checkout else None, api.server_port, state)
        finally:
            api.shutdown()
            thread.join()
