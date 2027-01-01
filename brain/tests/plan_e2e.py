"""Run ./server through a real saved plan and two rejected applies in a disposable home."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

SERVER = Path(__file__).resolve().parents[2] / "server"

HCLOUD = """#!/usr/bin/env python3
import json
import sys

def prices(amount):
    return [{"location": "hel1", "price_monthly": {"gross": amount}}]

match sys.argv[1:]:
    case ["server-type", "describe", "cpx42", "-o", "json"]:
        reply = dict(id=4, name="cpx42", cores=8, memory=16, disk=320, architecture="x86",
                     locations=[dict(name="hel1", available=True)])
    case ["api", "/pricing"]:
        reply = {"pricing": dict(currency="EUR", server_types=[dict(id=4, prices=prices("9.75"))],
                                 primary_ips=[dict(type="ipv4", prices=prices("0.55"))])}
    case ["api", path] if "?per_page=50&page=1" in path:
        reply = {path.split("?")[0][1:]: [], "meta": {"pagination": {"next_page": None}}}
    case _:
        sys.exit("Only synthetic inventory and pricing are available")
print(json.dumps(reply))
"""

TERRAFORM = """#!/bin/sh
set -eu
command=$1
case "$1" in -chdir=*) command=$2 ;; esac
case "$command" in
    init) test -z "${HCLOUD_TOKEN-}" ;;
    version|workspace|validate|plan|show) export HTTPS_PROXY=http://127.0.0.1:1 ;;
    *) echo "$command" > "$(dirname "$0")/blocked"; exit 1 ;;
esac
export HCLOUD_ENDPOINT=http://127.0.0.1:1/v1
exec "$(dirname "$0")/real-terraform" "$@"
"""


def check_seed(data):
    assert len(data.encode()) <= 32768
    seed = json.loads(data.split("\n", 1)[1])
    payload = base64.b64decode(seed["write_files"][0]["content"])
    with tarfile.open(fileobj=io.BytesIO(payload)) as outer:
        stage = json.load(outer.extractfile("late-commands.json"))[0][2]
    bundle = base64.b64decode(stage.split(' | base64 -d > "$work/bundle"')[0].split("'")[-2])
    assert hashlib.sha256(bundle).hexdigest() in stage
    with tarfile.open(fileobj=io.BytesIO(bundle)) as inner:
        assets = {item.name: inner.extractfile(item).read() for item in inner}
    public = b"".join(assets.values())
    assert not any(text in public for text in (b"api.together.xyz", b"TOGETHER_API_KEY", b"@GATEWAY@"))
    provider = json.loads(assets["config/goose/custom_providers/together.json"])
    assert provider["base_url"] == "http://100.90.80.70:3000/v1/chat/completions"
    assert provider["api_key_env"] == "BRAIN_GATEWAY_TOKEN"
    assert b"ip daddr 100.90.80.70 tcp dport 3000 accept" in assets["scripts/goose.nft"]
    assert b"ExecStartPre=+/usr/sbin/nft -f" in assets["scripts/vps/systemd/goose-serve.service"]


def exercise(home, checkout):
    tools = home / "bin"
    tools.mkdir()
    (tools / "python3").symlink_to(sys.executable)
    for command in ("age", "age-keygen", "ssh-keygen", "dirname", "git", "terraform"):
        binary = shutil.which(command)
        if not binary:
            sys.exit(f"Install {command} on PATH.")
        (tools / ("real-terraform" if command == "terraform" else command)).symlink_to(binary)
    for command, script in (("hcloud", HCLOUD), ("terraform", TERRAFORM)):
        (tools / command).write_text(script)
        (tools / command).chmod(0o700)

    drive = home / "Library/CloudStorage/ProtonDrive-fixture/My files"
    drive.mkdir(parents=True)
    env = dict(PATH=str(tools), HOME=str(home), PROTON_DRIVE_ROOT=str(drive),
               HCLOUD_TOKEN="0" * 64, CHECKPOINT_DISABLE="1")

    def run(*args, rejection=None, **extra):
        result = subprocess.run(args, env=env | extra, cwd=home, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=300)
        if rejection:
            assert result.returncode and rejection in result.stderr, result.stderr
        elif result.returncode:
            sys.exit(result.stderr)
        return result.stdout.strip()

    identity = home / "identity"
    options = subprocess.run(["age-keygen", "-h"], env=env, capture_output=True)
    flags = ["-pq=false"] if b"-pq" in options.stdout + options.stderr else []
    run("age-keygen", *flags, "-o", identity)
    recipient = run("age-keygen", "-y", identity)
    run("ssh-keygen", "-q", "-t", "ed25519", "-C", "owner", "-N", "", "-f", home / "owner")
    run(SERVER, "init", "brain", *(["--checkout", checkout] if checkout else []))
    private = Path(run(SERVER, "new-run", "brain"))
    assert private.parent == home / ".local/state/cloud-server/brain/runs"
    assert private.stat().st_mode & 0o777 == 0o700
    env["RUN"] = str(private)
    quote = run(SERVER, "plan", "brain", "--project", "fixture", "--run-id", "trial", "--gateway-ip", "100.90.80.70",
                "--identity", identity, "--recipient", recipient, "--ssh-public-key", home / "owner.pub")
    assert "9.75 + IPv4 0.55 = 10.30 EUR" in quote, quote
    approval = re.search(r"Approval code ([0-9a-f]{20})", quote)
    assert approval, quote
    code = approval[1]

    state = drive / "cloud-server/brain/terraform.tfstate"
    data = private / "tf-data"
    backend = json.loads((data / "terraform.tfstate").read_text())["backend"]
    assert backend["type"] == "local" and backend["config"]["path"] == str(state)
    plan = private / "review.tfplan"
    for path in (plan, private / "inputs.json", private / "ledger.json"):
        assert path.stat().st_mode & 0o077 == 0, path
    saved = json.loads(run("terraform", f"-chdir={private / 'terraform'}", "show", "-json", plan,
                           TF_DATA_DIR=str(data)))
    resources = {item["address"]: item["change"] for item in saved["resource_changes"]}
    assert set(resources) == {"hcloud_server.brain", "hcloud_ssh_key.brain", "hcloud_firewall.brain",
                              "terraform_data.setup[0]"}
    assert all(change["actions"] == ["create"] for change in resources.values())
    server = resources["hcloud_server.brain"]["after"]
    assert (server["server_type"], server["location"], server["image"]) == ("cpx42", "hel1", "debian-13")
    assert saved["variables"]["setup_server"]["value"] is True
    check_seed(saved["variables"]["user_data"]["value"])

    apply = (SERVER, "apply", "brain", "--backup", home / "backup.age", "--unlock-once", "--approve")
    wrong = ("0" if code[0] != "0" else "1") + code[1:]
    run(*apply, wrong, rejection="explicit approval")
    with zipfile.ZipFile(plan, "a") as archive:
        archive.comment = b"changed after review"
    run(*apply, code, rejection="Plan or price changed")
    assert not (tools / "blocked").exists() and not (home / "backup.age").exists()
    assert state.read_bytes() == b"" and not (private / "terraform/terraform.tfstate").exists()
    record = json.loads((private.parents[1] / "active.json").read_bytes())
    cached = private.parents[1] / record["pin"]
    (cached / "scripts/netboot.py").write_text('raise AssertionError("must not run")')
    run(SERVER, "reconcile", "brain", rejection="Installer changed")
    print("Verified private gateway seed, CPX42 plan, Proton backend and approval, plan and runtime refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="local upstream checkout containing the pinned revision")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp).resolve(), options.checkout.resolve() if options.checkout else None)
