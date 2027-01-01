"""Owner-operated, disposable brain-test trial. Never select a production run."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "brain/tests"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "brain/tools"))
import runtime
from server import ROOT, Refused, directory, private_file, proton_root, require


def capture(*command):
    return subprocess.run(command, capture_output=True, text=True, check=True,
                          stdin=subprocess.DEVNULL, timeout=90).stdout.strip()


@contextmanager
def signer(folder):
    key = folder / "owner"
    capture("ssh-keygen", "-q", "-t", "ed25519", "-C", "trial", "-N", "", "-f", key)
    with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
        socket = Path(tmp) / "agent"
        with subprocess.Popen(["ssh-agent", "-D", "-a", socket], stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as agent:
            try:
                for _ in range(100):
                    if socket.exists():
                        break
                    time.sleep(0.05)
                os.environ["SSH_AUTH_SOCK"] = str(socket)
                capture("ssh-add", "-t", "4h", key)
                key.unlink()
                capture("ssh-add", "-T", key.with_suffix(".pub"))
                yield key.with_suffix(".pub")
            finally:
                agent.terminate()
                os.environ.pop("SSH_AUTH_SOCK", None)


def command(action, *flags, **env):
    subprocess.run([ROOT / "server", action, "brain", *flags], check=True, cwd=ROOT,
                   env=dict(os.environ) | env)


def record(run):
    ledger = json.loads((run / "ledger.json").read_bytes())
    require(ledger["run_id"] == os.environ["BRAIN_TRIAL"] and ledger["project"] == "brain-test"
            and not any(ledger["initial_inventory"].values()), "Unexpected trial identity or existing project resources.")
    return ledger


def retire(run, token):
    record(run)
    command("reconcile", HCLOUD_TOKEN=token)
    ledger = record(run)
    if ledger["live_ids"] or ledger["write_pending"] == "destroy":
        command("destroy", HCLOUD_TOKEN=token)
        review = record(run)["review"]
        require(review["action"] == "destroy", "Expected retirement of this trial only.")
        command("destroy", "--approve", review["code"], HCLOUD_TOKEN=token)
        command("reconcile", HCLOUD_TOKEN=token)
    final = record(run)
    require(not final["live_ids"] and not final["write_pending"] and
            not any(json.loads(capture("hcloud", "--context", "brain-test", "all", "list", "-o", "json")).values()),
            "Check the trial inventory before leaving. Charges may continue.")
    print("Verified empty project inventory. The ephemeral Tailscale node may take time to expire.")


def trial_run(local):
    directory(local)
    binding = local / "active.json"
    private_file(binding)
    run = Path(json.loads(binding.read_bytes())["run"])
    require(run.parent == local / "runs" and run.name.startswith("run-"), "Refusing a different deployment.")
    directory(run)
    return run


def trial_token(config):
    private_file(config)
    require(not config.stat().st_mode & 0o077, "Protect the hcloud config with owner-only permissions first.")
    with config.open("rb") as file:
        contexts = tomllib.load(file)["contexts"]
    matches = [entry["token"] for entry in contexts if entry.get("name") == "brain-test"]
    require(len(matches) == 1 and re.fullmatch("[A-Za-z0-9]{64}", matches[0]),
            "Expected one saved hcloud context named brain-test.")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--retire", metavar="TRIAL")
    opts = parser.parse_args()
    require(sys.platform == "darwin" and all(s.isatty() for s in (sys.stdin, sys.stdout, sys.stderr))
            and os.tcgetpgrp(0) == os.getpgrp(), "Use your private foreground Mac Terminal without redirection.")
    sys.dont_write_bytecode = True
    os.umask(0o077)
    for name in list(os.environ):
        if name not in ("HOME", "PATH", "LANG", "PROTON_DRIVE_ROOT", "TERM", "TMPDIR"):
            os.environ.pop(name)
    home = Path.home().resolve()
    if not os.environ.get("PROTON_DRIVE_ROOT"):
        roots = [p for p in (home / "Library/CloudStorage").glob("Proton*Drive*") if "(" not in p.name]
        require(len(roots) == 1, "Set PROTON_DRIVE_ROOT to the signed-in Drive folder.")
        os.environ["PROTON_DRIVE_ROOT"] = str(roots[0])
    proton_root(home)
    trial = opts.retire if opts.retire is not None else "trial-" + secrets.token_hex(6)
    require(re.fullmatch(r"trial-[a-f0-9]{12}", trial), "Use an exact disposable trial name.")
    os.environ["BRAIN_TRIAL"] = trial
    print(f"Isolated brain-test run {trial}. Keep this Terminal open.", flush=True)
    require(input("Type brain-test to use its saved local hcloud credential for this trial ") == "brain-test",
            "Cancelled before using the credential.")
    token = trial_token(home / ".config/hcloud/cli.toml")
    if opts.retire is None:
        require(not any(json.loads(capture("hcloud", "--context", "brain-test", "all", "list", "-o", "json")).values()),
                "Start with an empty brain-test project.")
        command("init", *(["--checkout", str(opts.checkout)] if opts.checkout else []))
    local = home / ".local/state/cloud-server/brain-trials" / trial
    run = trial_run(local)
    os.environ["RUN"] = str(run)
    release = runtime.verified(local)
    sys.path[:0] = [str(release / "scripts"), str(release / "skills/setup-hetzner-brain/scripts")]
    import mac_prompt
    mac_prompt.require_owner_tty()
    if opts.retire is not None:
        retire(run, token)
        return

    import live_probe
    import netboot
    netboot.console_ready()
    netboot.mac_node()
    peers = json.loads(capture("tailscale", "status", "--json")).get("Peer") or {}
    require(not any(peer.get("HostName") == "ai-brain" and peer.get("Online") is True for peer in peers.values()),
            "An ai-brain peer is online. Verify the existing node before starting a trial.")
    gateway = capture("tailscale", "ip", "-4")
    gateway_token = "bg_" + secrets.token_hex(32)
    identity = local / "identity.agekey"
    capture("age-keygen", "-pq=false", "-o", identity)
    recipient = capture("age-keygen", "-y", identity)
    with signer(local) as public, live_probe.fixture(gateway, gateway_token) as fixture:
        command("plan", "--project", "brain-test", "--run-id", trial, "--gateway-ip", gateway,
                "--identity", identity, "--recipient", recipient, "--ssh-public-key", public,
                HCLOUD_TOKEN=token)
        ledger = record(run)
        require(ledger["stage"] == "planned" and ledger["gateway_ip"] == gateway, "Check the plan.")
        print("Confirm the project, price, Tailscale grants and exclusive console access.")
        print("Use a one-use EPHEMERAL Tailscale key. No Together key or paid inference.")
        print("This buys the trial, unlocks once and retires its resources even on test failure.")
        code = input("Type the purchase approval code above to proceed, or Enter to stop ").strip()
        require(code and code == ledger["review"]["code"], "Cancelled before purchase.")
        try:
            command("apply", "--approve", code, "--backup", local / "backup.age", "--unlock-once",
                    "--ask-keys", HCLOUD_TOKEN=token, BRAIN_GATEWAY_TOKEN=gateway_token)
            fixture.verify(run, release)
            print("Verified private Goose and a resumed synthetic chat over Tailscale.", flush=True)
        finally:
            print(f"Checking trial retirement. If interrupted, repeat the command with --retire {trial}.", flush=True)
            retire(run, token)
    print("Trial passed and retired.")


if __name__ == "__main__":
    try:
        main()
    except Refused as error:
        sys.exit(str(error))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, EOFError, AssertionError,
            KeyboardInterrupt, subprocess.SubprocessError):
        sys.exit("Trial stopped. Verify brain-test inventory. Preserve the trial ID and original token for retirement.")
